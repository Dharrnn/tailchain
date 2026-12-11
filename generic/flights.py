"""The flights adapter (17 section 3): TailChain's store (bundles/demo.rl) copied into the generic schema, and the
parity check of the generic answer against TailChain's own why on every leg."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from tailchain import graph, mcp

from . import engine

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "bundles" / "demo.rl"
OUT = ROOT / "bundles" / "generic" / "flights-demo.rl"

DOMAIN = {"name": "flights-bts", "threshold": 15, "heavy": 60, "window": 1440,
          "source": "BTS On-Time Reporting via TailChain's store", "licence": "US Government work, public domain",
          "notes": "slack_min = scheduled turn - why v2 learned min turn (carrier x origin of the next leg)"}
CAUSES = [("late_aircraft", "inherited", "late aircraft delay"), ("carrier", "controllable", "carrier delay"),
          ("weather", "not_controllable", "weather delay"), ("nas", "not_controllable", "NAS delay"),
          ("security", "not_controllable", "security delay")]
CANCEL = {"A": "carrier", "B": "weather", "C": "nas", "D": "security"}
FIELD = {"late_aircraft": "late_aircraft_min", "carrier": "carrier_min", "weather": "weather_min",
         "nas": "nas_min", "security": "security_min"}

LEGS = """MATCH (l:Leg) RETURN l.id AS id, l.carrier AS carrier, l.flight AS flight, l.tail AS tail, l.origin AS o,
  l.dest AS d, l.sched_dep_utc AS sd, l.sched_arr_utc AS sa, l.dep_utc AS dep, l.arr_utc AS arr,
  l.dep_delay AS dd, l.arr_delay AS ad, l.cancelled AS cancelled, l.cancel_code AS cc,
  l.late_aircraft_min AS late_aircraft_min, l.carrier_min AS carrier_min, l.weather_min AS weather_min,
  l.nas_min AS nas_min, l.security_min AS security_min ORDER BY l.id"""
AIRPORTS = "MATCH (a:Airport) RETURN a.iata AS id, a.name AS name, a.loc.latitude AS lat, a.loc.longitude AS lon"
NEXT = "MATCH (a:Leg)-[r:NEXT_ON_TAIL]->(b:Leg) RETURN a.id AS a, b.id AS b, b.carrier AS bc, b.origin AS bo, " \
       "a.sched_arr_utc AS sa, b.sched_dep_utc AS sd, a.tail AS tail ORDER BY a.id, b.id"


def _q(db, text):
    cur = db.cursor()
    cur.execute(text)
    return cur.fetchall()


def load(path=DEMO):
    db = graph.open_store(path)
    try:
        legs = _q(db, LEGS)
        airports = _q(db, AIRPORTS)
        nxt = _q(db, NEXT)
    finally:
        db.close()
    return legs, airports, nxt


def build(src=DEMO, out=OUT):
    legs, airports, nxt = load(src)
    table = graph.min_turn_table()
    jobs = []
    for r in legs:
        causes = {c: r[FIELD[c]] for c, _, _ in CAUSES if (r[FIELD[c]] or 0) > 0}
        jobs.append({"id": r["id"], "label": f"{r['carrier']}{r['flight']} {r['o']}→{r['d']}",
                     "resources": [r["tail"]] if r["tail"] else [], "location_from": r["o"], "location_to": r["d"],
                     "sched_start": r["sd"], "sched_end": r["sa"], "start": r["dep"], "end": r["arr"],
                     "start_delay_min": r["dd"], "delay_min": r["ad"], "cancelled": bool(r["cancelled"]),
                     "cancel_cause": CANCEL.get(r["cc"]) if r["cancelled"] else None, "causes": causes})
    known = {a["id"] for a in airports}
    locations = [{"id": a["id"], "name": a["name"], "lat": a["lat"], "lon": a["lon"]} for a in airports]
    for j in jobs:
        for k in ("location_from", "location_to"):
            if j[k] not in known:
                known.add(j[k])
                locations.append({"id": j[k], "name": None, "lat": None, "lon": None})
    links = [{"a": r["a"], "b": r["b"], "resource": r["tail"], "gap_min": engine.mins(r["sa"], r["sd"]),
              "slack_min": engine.mins(r["sa"], r["sd"]) - graph.min_turn_for(table, r["bc"], r["bo"])}
             for r in nxt]
    causes = [{"code": c, "class": k, "label": lab, "rank": i} for i, (c, k, lab) in enumerate(CAUSES)]
    counts = engine.write_store(out, DOMAIN, causes, locations, jobs, links, "aircraft")
    return counts


def parity(out_json=None, store=OUT, demo=DEMO, progress=True):
    tc = graph.open_store(demo)
    gen = engine.connect(store)
    ids = [r["id"] for r in _q(tc, "MATCH (l:Leg) RETURN l.id AS id ORDER BY l.id")]
    n, bad, decisions, rules = 0, [], {}, {}
    t0 = time.time()
    for i in ids:
        res = graph.why(tc, i)
        try:
            dc = mcp.decision_chain(res)
        except TypeError:   # a diverted leg's not-late summary (14 section 4)
            dc = {"decision": "not_late", "root": None}
        mine = (dc["decision"], dc["root"]["leg_id"] if dc.get("root") else None)
        g = engine.why(gen, i)
        theirs = (g["decision"], g.get("root_id"))
        decisions[g["decision"]] = decisions.get(g["decision"], 0) + 1
        rules[g.get("rule") or "none"] = rules.get(g.get("rule") or "none", 0) + 1
        if mine == theirs:
            n += 1
        else:
            bad.append({"id": i, "tailchain": mine, "generic": theirs})
        if progress and (n + len(bad)) % 5000 == 0:
            print(f"  {n + len(bad)}/{len(ids)} ({time.time() - t0:.0f}s) mismatches {len(bad)}", file=sys.stderr)
    casc = engine.cascade(gen)
    result = {"legs": len(ids), "agree": n, "mismatches": bad, "decisions": decisions, "rules": rules,
              "cascade": casc, "seconds": round(time.time() - t0)}
    if out_json:
        Path(out_json).parent.mkdir(parents=True, exist_ok=True)
        Path(out_json).write_text(json.dumps(result, indent=1, default=str))
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m generic.flights")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    p = sub.add_parser("parity")
    p.add_argument("--out", default=str(ROOT / "generic" / "results" / "flights-parity.json"))
    a = ap.parse_args(argv)
    if a.cmd == "build":
        print(json.dumps(build(), indent=1))
        return 0
    if not OUT.exists():
        print("building", OUT, file=sys.stderr)
        print(json.dumps(build()), file=sys.stderr)
    res = parity(a.out)
    print(f"{res['agree']:,} of {res['legs']:,} agree, {len(res['mismatches'])} mismatches ({res['seconds']} s)")
    print("decisions", res["decisions"], "rules", res["rules"])
    print(engine.format_cascade(res["cascade"]))
    for m in res["mismatches"][:10]:
        print("MISMATCH", m)
    return 1 if res["mismatches"] else 0


if __name__ == "__main__":
    sys.exit(main())
