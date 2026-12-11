"""Delay fingerprints and "find delays like this one": Relate VECTOR search as agent memory (no ML model).

Every Decision gets a fixed numeric fingerprint (derived, like the Decision itself; never exported to the web bundle).
add_fingerprints(path) writes it and the VECTOR INDEX decision_fp; queries/similar_delays.cypher reads it back and
runs Cypher 25 `SEARCH d IN (VECTOR INDEX decision_fp FOR q.fp LIMIT n) SCORE AS score`, then walks to root and cause.
Command: PYTHONPATH=. .venv/bin/python -m tailchain.similar <store.rl>
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys

from tailchain import graph

DIMS = ("log_delay", "share_carrier", "share_nas", "share_weather", "share_security", "hops", "root_slack",
        "program_in_force", "cancelled", "untraceable", "hour_sin", "hour_cos")
BATCH = 2000
FEATURES = "decision_fingerprint_features"
INDEX = ("CREATE VECTOR INDEX decision_fp IF NOT EXISTS FOR (d:Decision) ON (d.fp) OPTIONS {indexConfig: "
         "{`vector.dimensions`: %d, `vector.similarity_function`: 'cosine'}}" % len(DIMS))
LOG_CAP = math.log1p(1440)          # a day of delay maps to 1.0
MAX_HOPS = 6                        # graph.MAX_HOPS: hops back / 6
SLACK_BASE, SLACK_SCALE = 45, 120   # root-turn slack: tanh((scheduled gap - 45 min) / 120 min), fixed constants


def _clip(x):
    return max(0.0, min(1.0, x))


def _t(iso):
    return dt.datetime.fromisoformat(iso) if iso else None


def fingerprint(row):
    """One Decision's features -> 12 floats, each roughly 0..1 (fixed constants, nothing fitted to the data).
    0 log_delay        log1p(arrival delay min) / log1p(1440); 0 for a cancelled or early leg
    1-4 share_*        carrier, NAS, weather, security minutes at the root leg, as a share of those four (0 if none)
    5 hops             hops back to the root / 6 (0 = the delay started on this leg)
    6 root_slack       0.5 + 0.5 * tanh((scheduled gap before the root leg - 45) / 120): ~0 no slack, 1 lots;
                       0.5 when the root has no earlier leg (or no root)
    7 program_in_force 1 if the Decision cites an FAA ground stop or delay program (CITES), else 0
    8 cancelled        1 if the leg was cancelled
    9 untraceable      1 if the verdict is untraceable (no root found)
    10-11 hour_sin/cos scheduled departure hour (UTC) on the circle, mapped to 0..1: 0.5 + 0.5 * sin/cos"""
    delay = max(row["arr_delay"] or 0, 0)
    mins = [max(row[k] or 0, 0) for k in ("carrier_min", "nas_min", "weather_min", "security_min")]
    total = sum(mins)
    shares = [m / total if total else 0.0 for m in mins]
    dep, prev = _t(row["root_dep"]), _t(row["prev_arr"])
    slack = 0.5 if not (dep and prev) else 0.5 + 0.5 * math.tanh(
        ((dep - prev).total_seconds() / 60 - SLACK_BASE) / SLACK_SCALE)
    sched = _t(row["sched_dep_utc"])
    angle = 2 * math.pi * (sched.hour + sched.minute / 60) / 24 if sched else 0.0
    fp = [_clip(math.log1p(delay) / LOG_CAP), *shares, _clip((row["hops"] or 0) / MAX_HOPS), slack,
          1.0 if row["cites"] else 0.0, 1.0 if row["cancelled"] else 0.0,
          1.0 if row["verdict"] == "untraceable" else 0.0, 0.5 + 0.5 * math.sin(angle), 0.5 + 0.5 * math.cos(angle)]
    assert len(fp) == len(DIMS)
    return [round(x, 6) for x in fp]


def add_fingerprints(path, log=print):
    """Write Decision.fp and the VECTOR INDEX decision_fp into the store at path (idempotent). Returns the count."""
    db = graph.open_store(path, read_only=False)
    try:
        rows = [{"id": r["id"], "fp": fingerprint(r)} for r in graph.run(db, FEATURES)]
        cur = db.cursor()
        try:
            cur.execute(INDEX)
            for i in range(0, len(rows), BATCH):
                cur.execute("UNWIND $rows AS r MATCH (d:Decision {id: r.id}) SET d.fp = r.fp", {"rows": rows[i:i + BATCH]})
            db.conn.commit()
        except Exception:
            db.conn.rollback()
            raise
    finally:
        db.close()
    log(f"{path}: {len(rows)} Decision fingerprints ({len(DIMS)} dims) and VECTOR INDEX decision_fp")
    return len(rows)


def similar(db, leg_id, k=5):
    return graph.run(db, "similar_delays", {"id": leg_id, "n": int(k) + 1, "k": int(k)})


_CAUSE = {"NAS": "air traffic", "carrier": "airline", "weather": "weather", "security": "security"}


def _label(cause, hops):
    if cause is None or cause == "unknown":
        return "no root found"
    return f"{_CAUSE.get(cause, cause)} {hops} back" if hops else f"{_CAUSE.get(cause, cause)}, on this flight"


def similar_text(leg_id, rows):
    if not rows:
        return (f"no similar delays for {leg_id}: it has no Decision (not late?) or this store has no fingerprints "
                f"(run: PYTHONPATH=. .venv/bin/python -m tailchain.similar <store>)")
    r0 = rows[0]
    qd = "cancelled" if r0["q_delay"] is None else f"{r0['q_delay']:+d}"
    out = [f"Delays like {r0['q_flight']} {r0['q_origin']}→{r0['q_dest']} {leg_id[:10]} "
           f"({qd}, {_label(r0['q_cause'], r0['q_hops'])}, {r0['q_verdict']}); "
           f"{len(rows)} nearest by fingerprint (vector search, then the graph):"]
    for r in rows:
        delay = "cancelled" if r["arr_delay"] is None else f"{r['arr_delay']:+d}"
        root = f", root {r['root_airport']}" if r["root_airport"] else ""
        old = "precedent" if r["precedent"] else "later"
        out.append(f"  {r['flight']} {r['origin']}→{r['dest']} {r['leg_id'][:10]} ({delay}, "
                   f"{_label(r['cause'], r['hops_back'])}{root}): {r['verdict']}, {old}, similarity {r['score']:.3f}")
    return "\n".join(out)


def cmd_similar(args):
    from tailchain import cli
    date = args.date or (args.leg[:10] if graph.LEG_RE.match(args.leg) else None)
    db = graph.open_store(cli.resolve_store(args.store, date))
    try:
        leg_id = graph.resolve_leg(db, args.leg, args.date, verb="similar")
    except graph.Ambiguous as e:
        print(str(e))
        return 2
    rows = similar(db, leg_id, args.k)
    print(json.dumps(rows, indent=2) if args.json else similar_text(leg_id, rows))
    return 0 if rows else 1


def register(sub, common):
    s = common(sub.add_parser("similar", help="delays like this one: vector search over Decision fingerprints"))
    s.add_argument("leg", help="a leg id or a flight like OH5376 (with --date)")
    s.add_argument("--date")
    s.add_argument("--k", type=int, default=5)
    s.set_defaults(fn=cmd_similar)


TOOL = {"name": "similar_delays",
        "description": "Agent memory by resemblance: 'find delays like this one'. Reads the leg's Decision fingerprint "
                       "(12 fixed numbers: delay size, cause shares at the root, hops back, root-turn slack, FAA "
                       "program in force, cancelled, untraceable, departure hour), runs a Relate VECTOR search "
                       "(Cypher 25 SEARCH, cosine) for the k nearest Decisions, then the graph: each one's root "
                       "airport, cause, verdict, hops back, and whether it is a precedent (decided earlier). Resemblance "
                       "is a hint, not a cause: read why_late on a neighbour before relying on it.",
        "inputSchema": {"type": "object", "required": ["leg_id"], "properties": {
            "leg_id": {"type": "string", "description": "leg id, e.g. 2026-09-20:OH:5376:DCA"},
            "k": {"type": "integer", "default": 5, "description": "neighbours to return (at most 20)"}}},
        "annotations": {"readOnlyHint": True}}


def mcp_handler(db, args):
    k = max(1, min(int(args.get("k", 5)), 20))
    return {"leg_id": args["leg_id"], "similar": similar(db, args["leg_id"], k)}


if __name__ == "__main__":
    add_fingerprints(sys.argv[1])
