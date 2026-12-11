"""Backtest of the carry rule: from the inbound alone, predict "this leg departs >= 15 min late".

Prediction (known before the leg departs): passed = max(0, inbound arr_delay - max(0, gap - min_turn)) >= 15, the
walk's carry rule (graph._attribute) with the learned min turn of the departing leg's carrier x origin. Baseline:
the inbound arrived >= 15 min late (no slack). Truth: BTS dep_delay >= 15. Legs with no dep_delay (cancelled) are
left out. Descriptive and after the fact on the demo days, not pre-registered.

    python -m tailchain.backtest   ->  results/backtest.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from tailchain import graph

OUT = graph.ROOT / "results" / "backtest.json"
STORE = graph.ROOT / "bundles" / "demo.rl"
LATE = graph.LATE_MIN


def predict(in_arr_delay, gap, mt):
    """The carry rule's delay passed on to the next leg, in minutes (an inbound with no arrival passes 0)."""
    late = 0 if in_arr_delay is None else max(0, in_arr_delay)
    return max(0, late - max(0, gap - mt))


def _scores(tp, fp, fn, tn):
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    f1 = 2 * prec * rec / (prec + rec) if prec and rec else (0.0 if prec is not None and rec is not None else None)
    n = tp + fp + fn + tn
    r = lambda v: None if v is None else round(v, 4)  # noqa: E731
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": r(prec), "recall": r(rec), "f1": r(f1),
            "predicted_late": tp + fp}


def _score(rows, key):
    tp = sum(1 for r in rows if r[key] and r["actual"])
    fp = sum(1 for r in rows if r[key] and not r["actual"])
    fn = sum(1 for r in rows if not r[key] and r["actual"])
    tn = len(rows) - tp - fp - fn
    return _scores(tp, fp, fn, tn)


def _block(rows):
    return {"legs": len(rows), "base_rate": round(sum(r["actual"] for r in rows) / len(rows), 4),
            "carry_rule": _score(rows, "carry"), "naive_inbound_late": _score(rows, "naive")}


def rows_from(db):
    table = graph.min_turn_table()
    out = []
    for r in graph.run(db, "backtest_pairs"):
        if r["cancelled"] or r["dep_delay"] is None:
            continue                                   # no departure to score
        gap = graph._mins(r["sched_dep_utc"]) - graph._mins(r["in_sched_arr_utc"])
        mt = graph.min_turn_for(table, r["carrier"], r["origin"])
        d = None if r["in_cancelled"] else r["in_arr_delay"]
        out.append({"date": r["date"], "actual": r["dep_delay"] >= LATE, "carry": predict(d, gap, mt) >= LATE,
                    "naive": d is not None and d >= LATE})
    return out


def backtest(db):
    rows = rows_from(db)
    days = sorted({r["date"] for r in rows})
    return {"question": "from the inbound alone, will this leg depart >= 15 min late?",
            "store": "bundles/demo.rl", "truth": "BTS dep_delay >= 15",
            "carry_rule": "passed = max(0, inbound arr_delay - max(0, gap - min_turn)) >= 15; min_turn from "
                          "web/data/min_turn.json (departing leg's carrier x origin)",
            "baseline": "inbound arrived >= 15 min late (no slack)",
            "scope": "legs with an inbound (NEXT_ON_TAIL) and a BTS departure delay (cancelled legs left out)",
            "caveat": "descriptive, computed after the fact on the demo days; not pre-registered, not a forecast "
                      "of future days; the min-turn table was learned on 1-15 Sep, before these days",
            "overall": _block(rows), "per_day": {d: _block([r for r in rows if r["date"] == d]) for d in days}}


def main():
    db = graph.open_store(STORE)
    try:
        res = backtest(db)
    finally:
        db.close()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    return res


if __name__ == "__main__":
    o = main()["overall"]
    json.dump(o, sys.stdout, indent=1)
    print()
