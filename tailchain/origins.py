"""Fan-out: origins of an airport-day, the worst root of a region (design notes 05 §11)."""
from __future__ import annotations

from tailchain import graph, mcp

CAUSES = ("carrier", "NAS", "weather", "security", "untraceable")


def _trace(db, leg):
    """(root leg or None, cause) by the hard rule bts-codes-v1, else the asked leg as its own root."""
    path = graph.path_of(db, leg["leg_id"])
    root = graph.bts_rule_root(path) or mcp._own_root(path[0])
    cause = mcp.root_cause(root)[0] if root else "untraceable"
    return root, cause if cause in CAUSES else "untraceable"


def traced_legs(db, airports, date):
    """Every late-aircraft departure of the airports on `date`, traced: [{leg_id, minutes, root_leg_id, root_airport,
    cause, hops_back}]."""
    out = []
    for iata in airports:
        for leg in graph.run(db, "origins_population", {"iata": iata, "date": date}):
            root, cause = _trace(db, leg)
            out.append({"leg_id": leg["leg_id"], "airport": iata, "minutes": leg["late_aircraft_min"],
                        "root_leg_id": root["leg_id"] if root else None,
                        "root_airport": root["origin"] if root else None, "cause": cause,
                        "hops_back": root["hops"] if root else None})
    return out


def _by_cause(legs):
    total = sum(x["minutes"] for x in legs)
    mins = {c: sum(x["minutes"] for x in legs if x["cause"] == c) for c in CAUSES}
    return {c: {"minutes": m, "share": m / total if total else 0.0} for c, m in mins.items()}


def origins_at(db, airport, date):
    airport = airport.upper()
    graph.require_date(db, date)
    legs = traced_legs(db, [airport], date)
    total = sum(x["minutes"] for x in legs)
    by_airport = {}
    for x in legs:
        if x["root_airport"]:
            by_airport[x["root_airport"]] = by_airport.get(x["root_airport"], 0) + x["minutes"]
    ranked = sorted(by_airport.items(), key=lambda kv: (-kv[1], kv[0]))
    return {"airport": airport, "date": date, "late_aircraft_departures": len(legs), "late_aircraft_minutes": total,
            "by_cause": _by_cause(legs),
            "by_root_airport": [{"airport": a, "minutes": m} for a, m in ranked],
            "top_root_airport": ranked[0][0] if ranked else None, "legs": legs}


def origins_text(r):
    shares = ", ".join(f"{c} {r['by_cause'][c]['share']:.1%}" for c in CAUSES if r["by_cause"][c]["minutes"])
    return (f"{r['airport']} {r['date']}: {r['late_aircraft_departures']} late-aircraft departures, "
            f"{r['late_aircraft_minutes']} min; {shares}; top root airport {r['top_root_airport']}")


def region(db, airports=None, centre=None, radius_km=300.0):
    """The airports of a worst_root question: the list as given, else every airport within radius_km of centre."""
    if airports:
        return [a.upper() for a in airports]
    c = graph.run(db, "airport_centre", {"iata": centre.upper()})
    if not c:
        raise ValueError(f"no airport {centre}")
    return [r["iata"] for r in graph.run(db, "airports_within", {"lat": c[0]["lat"], "lon": c[0]["lon"],
                                                                 "radius_km": float(radius_km)})]


def worst_root(db, date, airports=None, centre=None, radius_km=300.0):
    graph.require_date(db, date)
    airports = region(db, airports, centre, radius_km)
    legs = traced_legs(db, airports, date)
    roots = {}
    for x in legs:
        if x["root_leg_id"]:
            r = roots.setdefault(x["root_leg_id"], {"root_leg_id": x["root_leg_id"], "cause": x["cause"],
                                                    "root_airport": x["root_airport"], "minutes": 0, "legs": 0})
            r["minutes"] += x["minutes"]
            r["legs"] += 1
    ranked = sorted(roots.values(), key=lambda r: (-r["minutes"], r["root_leg_id"]))
    return {"date": date, "airports": airports, "late_aircraft_departures": len(legs),
            "late_aircraft_minutes": sum(x["minutes"] for x in legs), "by_cause": _by_cause(legs),
            "worst": ranked[0] if ranked else None, "roots": ranked}


def worst_text(r):
    w = r["worst"]
    head = f"{len(r['airports'])} airports {r['date']}: {r['late_aircraft_departures']} late-aircraft departures"
    if not w:
        return head + "; no traced root"
    return f"{head}; worst root {w['root_leg_id']} ({w['cause']}) explains {w['minutes']} min over {w['legs']} legs"
