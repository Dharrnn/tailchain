"""Your own graph: the private store `tailchain mcp --memory DIR` writes (design notes 03 §6, 07 §2).

Every write opens the store writable, runs one transaction, commits and closes. A locked store (or two writers racing to
create it) is retried every 10 ms for up to WAIT_S seconds."""
from __future__ import annotations

import time
from pathlib import Path

import relate

from tailchain import decisions, graph

WAIT_S = 10
CHAIN_KEYS = ("tail", "origin", "dest", "sched_dep_utc", "sched_arr_utc", "dep_delay", "arr_delay", "cancelled",
              "cancel_code", "late_aircraft_min", "carrier_min", "weather_min", "nas_min", "security_min")


def check_dir(path):
    """Refuse a memory store that is, or sits inside, a public store (resolved first, so a symlink cannot slip past)."""
    p = Path(path).expanduser().resolve()
    root = graph.ROOT.resolve()
    bad = [root / "bundles", root / "stores" / "days"]
    if any(p == b or b in p.parents for b in bad) or (p.parent == root / "stores" and p.suffix == ".rl"):
        raise SystemExit(f"--memory {path}: refusing to write into a public store (bundles/, stores/days/, stores/*.rl)")
    return p


def params(why, waits, by, trip=None):
    """memory_record.cypher's parameters from a why_late answer and the root leg's root_waits rows."""
    root, leg = why.get("root") or {}, why["leg_id"]
    return {"id": f"why:{leg}@{by}", "leg": leg, "verdict": why["decision"], "cause": root.get("cause"),
            "root_leg_id": root.get("leg_id"), "hops": root.get("hops_back"), "method": decisions.METHOD,
            "query_hash": decisions.query_hash(), "by": by, "trip": trip,
            "chain": [{"hops": h["hops"], "leg": {"leg_id": h["leg_id"], "flight": f"{h['carrier']}{h['flight']}",
                                                  "date": h["leg_id"][:10], **{k: h.get(k) for k in CHAIN_KEYS}}}
                      for h in why["path"]],
            "cites": [{"overlap_min": w["overlap_min"], "ref": {k: v for k, v in w.items() if k != "overlap_min"}}
                      for w in waits]}


def _locked(e):
    s = str(e)
    return "storage locked" in s or "ambiguous legacy storage role" in s


def write(path, statement, parameters):
    """One statement, one transaction on the private store at `path`; the rows it returns."""
    deadline = time.monotonic() + WAIT_S
    while True:
        try:
            conn = relate.connect(str(path))
            break
        except Exception as e:  # noqa: BLE001
            if not _locked(e) or time.monotonic() > deadline:
                raise
            time.sleep(0.01)
    try:
        cur = conn.cursor()
        cur.execute(statement, parameters)
        rows = [dict(r) for r in cur.fetchall()]
        conn.commit()
        return rows
    finally:
        conn.close()


def asked(path, leg_id):
    """The Decisions in the private store about leg_id ("you asked before"), latest commit first; [] when it does not
    exist yet."""
    if not Path(path).exists():
        return []
    try:
        db = graph.open_store(path)
    except Exception:  # noqa: BLE001  (being created by a writer right now)
        return []
    try:
        rows = graph.run(db, "memory_asked", {"id": leg_id})
    finally:
        db.close()
    return [{"decision_id": r["decision_id"], "leg_id": leg_id, "verdict": r["verdict"], "cause": r["cause"],
             "root_leg_id": r["root_leg_id"], "root_airport": None, "hops_back": r["hops_back"], "at": r["at"]}
            for r in rows]


def record(db, memory, leg_id, by, trip, why_fn, args):
    """record_decision: why_late's answer for the leg, written into the private store in one transaction."""
    t0 = time.perf_counter()
    why = why_fn(db, {**args, "leg_id": leg_id})
    waits = graph.run(db, "root_waits", {"id": why["root"]["leg_id"]}) if why.get("root") else []
    p = params(why, waits, by, trip)
    row = write(memory, graph.statement("memory_record"), p)[0]
    return {"written": True, "committed": True, "decision_id": row["decision_id"], "seq": row["seq"], "at": row["at"],
            "ms": round((time.perf_counter() - t0) * 1000, 2), "by": by, "trip": trip, "leg_id": leg_id,
            "verdict": why["decision"], "cause": (why.get("root") or {}).get("cause"),
            "root_leg_id": (why.get("root") or {}).get("leg_id"),
            "hops_back": (why.get("root") or {}).get("hops_back"), "cites": [w["id"] for w in waits],
            "summary": why["summary"], "memory": str(memory),
            "evidence": {"cypher": ["queries/why_late.cypher", "queries/root_waits.cypher",
                                    "queries/memory_record.cypher"],
                         "transaction": "one statement, one transaction, committed before this answer",
                         "private": "written to the --memory store only; the public store is opened read-only"}}
