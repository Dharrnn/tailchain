"""The README headline findings (EVIDENCE.md rows 22-24), per month store and in total. Opens every store read-only.

python -m tailchain.month_findings [stores...]   (default: every stores/2026-0?.rl that exists)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from tailchain import graph

ROOT = graph.ROOT
OUT = ROOT / "results" / "month_findings.json"
VERDICTS = ("controllable", "not_controllable", "untraceable")

POPULATION = """MATCH (l:Leg) WHERE NOT l.cancelled AND l.late_aircraft_min >= 15
RETURN count(l) AS flights, sum(l.late_aircraft_min) AS minutes"""
BY_VERDICT = """MATCH (d:Decision)-[:ABOUT]->(l:Leg) WHERE NOT l.cancelled AND l.late_aircraft_min >= 15
RETURN d.verdict AS verdict, count(l) AS flights, sum(l.late_aircraft_min) AS minutes"""
THREE_HOUR = """MATCH (d:Decision {verdict: 'controllable'})-[:ABOUT]->(l:Leg)
WHERE d.hops >= 1 AND l.arr_delay >= 180 AND l.late_aircraft_min >= 15
RETURN count(l) AS n"""
LEGS = "MATCH (l:Leg) RETURN count(l) AS n"
DECISIONS = "MATCH (d:Decision) RETURN count(d) AS n"
DECIDABLE = "MATCH (l:Leg) WHERE l.cancelled OR l.arr_delay >= 15 RETURN count(l) AS n"  # queries/decision_population


def _one(db, text, key):
    return graph.run_text(db, text)[0][key] or 0


def findings(path):
    """The headline numbers of one store, opened read-only."""
    t0 = time.perf_counter()
    db = graph.open_store(path)
    try:
        pop = graph.run_text(db, POPULATION)[0]
        flights, minutes = pop["flights"] or 0, pop["minutes"] or 0
        rows = {r["verdict"]: r for r in graph.run_text(db, BY_VERDICT)}
        by = {v: {"flights": (rows.get(v) or {}).get("flights") or 0,
                  "minutes": (rows.get(v) or {}).get("minutes") or 0} for v in VERDICTS}
        other = {k: r for k, r in rows.items() if k not in VERDICTS}
        out = {"store": Path(path).name, "path": db.path, "legs": _one(db, LEGS, "n"),
               "decisions": _one(db, DECISIONS, "n"),
               "late_aircraft": {"flights": flights, "minutes": minutes},
               "by_verdict": _shares(by, minutes),
               "undecided": {"flights": flights - sum(b["flights"] for b in by.values()),
                             "minutes": minutes - sum(b["minutes"] for b in by.values())},
               "three_hour_controllable": _one(db, THREE_HOUR, "n"), "decidable": _one(db, DECIDABLE, "n")}
        # complete: decisions.run finished (one Decision per decidable leg, every late-aircraft leg decided)
        out["complete"] = out["decisions"] == out["decidable"] and out["undecided"]["flights"] == 0
        if other:
            out["other_verdicts"] = other
    finally:
        db.close()
    out["seconds"] = round(time.perf_counter() - t0, 2)
    return out


def _shares(by, minutes):
    return {v: {**b, "share": round(b["minutes"] / minutes, 4) if minutes else 0.0} for v, b in by.items()}


def total(per):
    minutes = sum(p["late_aircraft"]["minutes"] for p in per)
    by = {v: {"flights": sum(p["by_verdict"][v]["flights"] for p in per),
              "minutes": sum(p["by_verdict"][v]["minutes"] for p in per)} for v in VERDICTS}
    return {"stores": [p["store"] for p in per], "legs": sum(p["legs"] for p in per),
            "decisions": sum(p["decisions"] for p in per),
            "late_aircraft": {"flights": sum(p["late_aircraft"]["flights"] for p in per), "minutes": minutes},
            "by_verdict": _shares(by, minutes),
            "undecided": {k: sum(p["undecided"][k] for p in per) for k in ("flights", "minutes")},
            "three_hour_controllable": sum(p["three_hour_controllable"] for p in per),
            "seconds": round(sum(p["seconds"] for p in per), 2)}


def default_stores():
    return sorted(p for p in (ROOT / "stores").glob("2026-0?.rl") if not p.name.endswith(".building.rl"))


def table(per, tot):
    head = (f"{'store':<14}{'legs':>9}{'decisions':>10}{'LA flights':>11}{'LA min':>11}"
            f"{'ctrl':>7}{'not':>7}{'untr':>7}{'3h ctrl':>8}{'sec':>7}")
    lines = [head, "-" * len(head)]
    for r in [*per, {**tot, "store": "TOTAL"}]:
        b = r["by_verdict"]
        lines.append(f"{r['store']:<14}{r['legs']:>9,}{r['decisions']:>10,}{r['late_aircraft']['flights']:>11,}"
                     f"{r['late_aircraft']['minutes']:>11,}" + "".join(f"{b[v]['share']:>7.1%}" for v in VERDICTS)
                     + f"{r['three_hour_controllable']:>8,}{r['seconds']:>7.1f}")
    return "\n".join(lines)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    paths = [Path(a) for a in args] or default_stores()
    if not paths:
        print("error: no stores (none given, no stores/2026-0?.rl)", file=sys.stderr)
        return 2
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        print(f"error: no such store: {', '.join(missing)}", file=sys.stderr)
        return 2
    per = [findings(p) for p in paths]
    done = [p for p in per if p["complete"]]
    for p in per:
        if not p["complete"]:
            print(f"warning: {p['store']} incomplete ({p['decisions']:,} Decisions for {p['decidable']:,} decidable "
                  f"legs, {p['undecided']['flights']:,} late-aircraft legs undecided); left out of the total",
                  file=sys.stderr)
    if not done:
        print("error: no complete store", file=sys.stderr)
        return 1
    tot = {**total(done), "excluded": [p["store"] for p in per if not p["complete"]]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"query": {"population": POPULATION, "by_verdict": BY_VERDICT,
                                         "three_hour": THREE_HOUR},
                               "months": per,
                               "total": tot, "note": "total shares are recomputed from summed minutes"}, indent=2) + "\n")
    print(table(per, tot))
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
