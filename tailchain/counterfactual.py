"""What if the root of a delay had left on time? A counterfactual run in a Relate transaction that is rolled back.

The rotation of the root's aircraft (the root, then its later legs through the end of the next local date) is copied
into an in-memory Relate store. Inside one explicit transaction the root's own-cause minutes are removed and the
carry rule (replicate/_raw/05-decision-logic.md section 10: `carry`, `shift`) is stepped one NEXT_ON_TAIL hop at a time
until nothing changes; the tallies are read; the transaction is rolled back and the store is checked to be as it was.
`reference()` is the same rule in plain Python; both must agree exactly. The public store is never written.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json

import relate

from tailchain import graph

LATE = graph.LATE_MIN
MAX_STEPS = 64
SCHEMA_NOTE = ("one labelled simulation under TailChain's carry rule, not a forecast; cancellations, crew, "
               "maintenance and gates are not modelled")


class CounterfactualError(Exception):
    pass


def last_date(leg_id):
    return (dt.date.fromisoformat(leg_id[:10]) + dt.timedelta(days=1)).isoformat()


def carry(late_arr, gap_min, mt):
    """What a leg arriving late_arr passes on to the next leg: max(0, late - max(0, gap - min turn))."""
    late = 0 if late_arr is None else max(0, late_arr)
    return max(0, late - max(0, gap_min - mt))


def shift(v, delta):
    """A delay moved by delta, floored at on time (or at the observed value when early)."""
    return None if v is None else max(v + delta, min(v, 0))


def rotation(db, root_id):
    """The root's rotation as dicts in order (hop 0 = the root), each with its min turn (min_turn.json) and p0, the
    delay passed into it as flown."""
    table = graph.min_turn_table()
    rows = graph.run(db, "counterfactual_chain", {"leg_id": root_id, "last": last_date(root_id)})
    legs = []
    for i, r in enumerate(rows):
        mt = graph.min_turn_for(table, r["carrier"], r["origin"])
        p0 = 0 if i == 0 else carry(rows[i - 1]["arr_delay"], r["gap_min"], mt)
        legs.append({**r, "mt": mt, "p0": p0})
    return legs


def _root_delta(root, own_min):
    """Minutes removed from the root's delays: its own cause's minutes (all of its delay when BTS gives none)."""
    arr = root["arr_delay"] or 0
    return -(own_min if own_min else max(0, arr))


def reference(legs, own_min):
    """Pure Python: [(arr, dep)] after the root left on time, the carry rule applied along the rotation."""
    delta = _root_delta(legs[0], own_min)
    out = [(shift(legs[0]["arr_delay"], delta), shift(legs[0]["dep_delay"], delta))]
    for prev, l in zip(legs, legs[1:]):
        d = carry(None if prev["cancelled"] else out[-1][0], l["gap_min"], l["mt"]) - l["p0"]
        out.append((shift(l["arr_delay"], d), shift(l["dep_delay"], d)))
    return out


def tally(arrs_before, arrs_after):
    late = lambda v: v is not None and v >= LATE  # noqa: E731
    return {"legs_late_before": sum(map(late, arrs_before)), "legs_late_after": sum(map(late, arrs_after)),
            "delay_min_before": sum(max(0, v) for v in arrs_before if v is not None),
            "delay_min_after": sum(max(0, v) for v in arrs_after if v is not None),
            "flipped_to_on_time": sum(1 for b, a in zip(arrs_before, arrs_after) if late(b) and not late(a))}


def _snapshot(cur):
    cur.execute("MATCH (l:Leg) RETURN l.id AS id, l.arr AS arr, l.dep AS dep, l.arr0 AS arr0, l.dep0 AS dep0 "
                "ORDER BY id")
    rows = [(r["id"], r["arr"], r["dep"], r["arr0"], r["dep0"]) for r in cur.fetchall()]
    cur.execute("MATCH ()-[r:NEXT_ON_TAIL]->() RETURN count(r) AS n")
    n = cur.fetchall()[0]["n"]
    return {"legs": len(rows), "edges": n, "sha256": hashlib.sha256(json.dumps(rows).encode()).hexdigest()}


def in_relate(legs, own_min):
    """Run the counterfactual inside a Relate transaction on an in-memory store, roll it back, and return
    ({after: [(arr, dep)], steps, store_before, store_after, rolled_back}). Raises if the rollback left a change."""
    conn = relate.connect(":memory:")
    try:
        cur = conn.cursor()
        rows = [{"id": l["id"], "hop": i, "arr0": l["arr_delay"], "dep0": l["dep_delay"], "arr": l["arr_delay"],
                 "dep": l["dep_delay"], "mt": l["mt"], "p0": l["p0"], "cancelled": bool(l["cancelled"])}
                for i, l in enumerate(legs)]
        cur.execute("UNWIND $rows AS r CREATE (:Leg {id: r.id, hop: r.hop, arr0: r.arr0, dep0: r.dep0, arr: r.arr, "
                    "dep: r.dep, mt: r.mt, p0: r.p0, cancelled: r.cancelled})", {"rows": rows})
        cur.execute("UNWIND $rows AS r MATCH (a:Leg {id: r[0]}) MATCH (b:Leg {id: r[1]}) "
                    "CREATE (a)-[:NEXT_ON_TAIL {gap_min: r[2]}]->(b)",
                    {"rows": [[a["id"], b["id"], b["gap_min"]] for a, b in zip(legs, legs[1:])]})
        conn.commit()
        before = _snapshot(cur)
        conn.autocommit = False                      # the first statement opens the transaction
        delta = _root_delta(legs[0], own_min)
        floor = lambda k: f"(CASE WHEN l.{k}0 < 0 THEN l.{k}0 ELSE 0 END)"  # noqa: E731  min(v, 0)
        cur.execute("MATCH (l:Leg {id: $id}) SET " + ", ".join(
            f"l.{k} = CASE WHEN l.{k}0 IS NULL THEN null WHEN l.{k}0 + $d > {floor(k)} THEN l.{k}0 + $d "
            f"ELSE {floor(k)} END" for k in ("arr", "dep")), {"id": legs[0]["id"], "d": delta})
        step, steps = graph.statement("counterfactual_propagate"), 0
        while steps < MAX_STEPS:
            cur.execute(step)
            steps += 1
            if cur.fetchall()[0]["changed"] == 0:
                break
        else:
            raise CounterfactualError(f"no fixed point in {MAX_STEPS} steps")
        cur.execute("MATCH (l:Leg) RETURN l.hop AS hop, l.arr AS arr, l.dep AS dep ORDER BY hop")
        after = [(r["arr"], r["dep"]) for r in cur.fetchall()]
        conn.rollback()
        conn.autocommit = True
        after_store = _snapshot(cur)
        if after_store != before:
            raise CounterfactualError("the store changed across the rollback")
        return {"after": after, "steps": steps, "store_before": before, "store_after": after_store,
                "rolled_back": True}
    finally:
        conn.close()


def _leg_row(l, after):
    return {"leg_id": l["id"], "tail": l["tail"], "route": f"{l['origin']}→{l['dest']}", "date": l["date"],
            "arr_before": l["arr_delay"], "arr_after": after[0], "dep_before": l["dep_delay"], "dep_after": after[1]}


def _flight(l):
    return f"{l['id'].split(':')[1]}{l['id'].split(':')[2]}"


def what_if(db, leg_id):
    """Run `why` for leg_id, take its root, and ask what if the root had left on time. A dict; `found` False and a
    `note` when there is nothing to simulate."""
    from tailchain import cli
    why = cli.why_answer(db, leg_id)
    base = {"leg_id": leg_id, "found": why["found"], "root": None, "text": None, "note": None, "simulated": False,
            "caveat": SCHEMA_NOTE}
    if not why["found"]:
        return {**base, "note": f"no leg {leg_id} in this store"}
    root = why.get("root")
    if root is None:
        return {**base, "note": "no upstream root to remove: " + (why.get("reason") or why["summary"])}
    legs = rotation(db, root["leg_id"])
    if legs[0]["cancelled"]:
        return {**base, "root": root["leg_id"], "note": "the root was a cancellation; cancellations are not modelled"}
    own = root.get("minutes") or 0
    ref = reference(legs, own)
    run = in_relate(legs, own)
    if run["after"] != ref:
        raise CounterfactualError("Relate and the Python reference disagree")
    t = tally([l["arr_delay"] for l in legs], [a for a, _ in ref])
    r0 = legs[0]
    fewer = t["delay_min_before"] - t["delay_min_after"]
    text = (f"If {_flight(r0)} {r0['origin']}→{r0['dest']} had left on time, {r0['tail']}'s next {len(legs)} legs "
            f"through {last_date(root['leg_id'])} would have arrived with {fewer} fewer delay minutes "
            f"({t['legs_late_before']} late legs → {t['legs_late_after']}), simulated in a Relate transaction and "
            f"rolled back.")
    return {**base, "simulated": True, "root": root["leg_id"], "root_cause": root["cause"], "own_cause_min": own,
            "tail": r0["tail"], "counted_through": last_date(root["leg_id"]), "legs_counted": len(legs),
            "tally": {**t, "delay_min_saved": fewer}, "text": text, "steps": run["steps"],
            "rolled_back": run["rolled_back"], "store_unchanged": run["store_before"] == run["store_after"],
            "store_check": run["store_after"], "agrees_with_reference": True,
            "legs": [_leg_row(l, a) for l, a in zip(legs, ref)]}


# ---------------------------------------------------------------- CLI and MCP

def cmd_whatif(args):
    import sys
    from tailchain.cli import resolve_store
    date = args.date or (args.leg[:10] if graph.LEG_RE.match(args.leg) else None)
    db = graph.open_store(resolve_store(args.store, date))
    try:
        leg_id = graph.resolve_leg(db, args.leg, args.date, verb="whatif")
    except graph.Ambiguous as e:
        print(str(e))
        return 2
    graph.require_date(db, leg_id[:10])
    r = what_if(db, leg_id)
    print(json.dumps(r, indent=2, default=str) if args.json else (r["text"] or f"{leg_id}: {r['note']}"))
    return 0 if r["found"] else 1


def register(sub, common):
    w = common(sub.add_parser("whatif", help="what if the root of this late leg had left on time? (a rolled-back "
                                             "Relate transaction)"))
    w.add_argument("leg")
    w.add_argument("--date")
    w.set_defaults(fn=cmd_whatif)


MCP_TOOL = {
    "name": "what_if_on_time",
    "description": "What if the root of this late flight had left on time? Takes why_late's root, copies the "
                   "aircraft's rotation from the root through the end of the next local date into a private "
                   "in-memory Relate store, removes the root's own-cause minutes inside a transaction, steps the "
                   "carry rule along NEXT_ON_TAIL until nothing changes, reads the tallies (late legs, delay "
                   "minutes, legs that flip to on time) and rolls the transaction back (store_unchanged confirms "
                   "it). Never touches the public store. One labelled simulation, not a forecast.",
    "inputSchema": {"type": "object", "properties": {
        "leg_id": {"type": "string", "description": "YYYY-MM-DD:CC:NNNN:XXX"},
        "flight": {"type": "string", "description": "carrier + number, e.g. OH5376"},
        "date": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$", "description": "YYYY-MM-DD, scheduled local "
                                                                                       "departure date"}},
        "anyOf": [{"required": ["leg_id"]}, {"required": ["flight", "date"]}]},
    "annotations": {"readOnlyHint": True},
}


def mcp_handler(db, args):
    from tailchain import mcp
    leg_id = mcp._leg_of(db, args)
    graph.require_date(db, leg_id[:10])
    return what_if(db, leg_id)
