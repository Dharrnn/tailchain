"""The learned minimum-turn table, why v2 (05 §2), frozen in web/data/min_turn.json."""
from __future__ import annotations

import datetime as dt
import json
import statistics
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "web" / "data" / "min_turn.json"


def min_turn_from_turns(turns, pair_min=10, carrier_min=30, shrink=30):
    # turns: [(carrier, airport, actual turn min)], carrier/airport = the departing (outbound) leg's
    by_c, by_ca = {}, {}
    for carrier, airport, turn in turns:
        if 0 <= turn <= 300:                    # outside 0..300 is a swap or a data error, not a turn
            by_c.setdefault(carrier, []).append(turn)
            by_ca.setdefault(f"{carrier}:{airport}", []).append(turn)
    glob = statistics.median(t for v in by_c.values() for t in v)
    car = {c: statistics.median(v) for c, v in by_c.items() if len(v) >= carrier_min}
    ca = {}
    for k, v in by_ca.items():
        if len(v) >= pair_min:
            base = car.get(k.split(":")[0], glob)         # the UNROUNDED carrier median, else global
            ca[k] = round((len(v) * statistics.median(v) + shrink * base) / (len(v) + shrink))
    return {"rule": "PREREG A2.8 (b): median actual turn of BTS-coded late-aircraft pairs (outbound late_aircraft >= "
                    f"15, inbound >= 15 late) per carrier x airport, shrunk to the carrier median with weight {shrink} "
                    f"(>= {pair_min} pairs); carriers with < {carrier_min} pairs use the global median. Turns outside "
                    "0..300 min dropped; values rounded to whole minutes. Key: the departing leg's carrier and origin.",
            "pairs": sum(len(v) for v in by_c.values()), "global": round(glob),
            "carrier": {c: round(v) for c, v in sorted(car.items())}, "carrier_airport": dict(sorted(ca.items()))}


def _mins(t):
    if isinstance(t, str):
        t = dt.datetime.fromisoformat(t)
    return int((t - dt.datetime(2000, 1, 1)).total_seconds() // 60)


def learn_min_turn(store, lo="2026-09-01", hi="2026-09-15"):
    """From a month store, by queries/why_min_turn.cypher."""
    from tailchain import graph
    import relate
    conn = relate.connect(str(store), read_only=True)
    rows = graph.run(conn, "why_min_turn", {"lo": lo, "hi": hi})
    turns = [(r["carrier"], r["airport"], _mins(r["dep_utc"]) - _mins(r["arr_utc"])) for r in rows]
    return {**min_turn_from_turns(turns), "days": [lo, hi]}


def learn_from_legs(legs, links, lo="2026-09-01", hi="2026-09-15"):
    """The same population as why_min_turn.cypher, computed over parsed legs (no month store needed)."""
    by_id = {l["id"]: l for l in legs}
    turns = []
    for a, b, _ in links:
        u, x = by_id[a], by_id[b]
        if not (lo <= x["date"] <= hi) or x["cancelled"] or u["cancelled"]:
            continue
        if (x["late_aircraft_min"] or 0) >= 15 and u["arr_delay"] is not None and u["arr_delay"] >= 15 \
                and x["dep_utc"] and u["arr_utc"]:
            turns.append((x["carrier"], x["origin"], _mins(x["dep_utc"]) - _mins(u["arr_utc"])))
    return {**min_turn_from_turns(turns), "days": [lo, hi]}


def write(result, path=PATH):
    with open(path, "w") as f:
        json.dump(result, f, indent=2)
