"""Blast radius of a regional disruption (design notes 07 §1 blast_text, §2 blast_radius)."""
from __future__ import annotations

from tailchain import graph

CODE = {"A": "carrier", "B": "weather", "C": "NAS", "D": "security"}


def blast(db, airport, frm, to, radius_km=300.0, as_of=None, tie_by_id=False):
    """{found, airport, radius_km, from, to, airports, cancelled} with cancelled sorted by (departure, leg id) and each
    downstream list sorted by (hops, scheduled departure)."""
    airport = airport.upper()
    c = graph.run(db, "airport_centre", {"iata": airport})
    if not c:
        return {"found": False, "error": f"no airport {airport}"}
    row = graph.run(db, "blast_radius", {"lat": c[0]["lat"], "lon": c[0]["lon"], "radius_km": float(radius_km),
                                         "from": frm.rstrip("Z"), "to": to.rstrip("Z")})[0]
    cutoff = graph.to_utc_naive(as_of)
    cancelled = [x for x in row["cancelled"] if not cutoff or x["sched_dep_utc"] <= cutoff]
    # CLI: by departure only, ties in statement order (acceptance 15 §5 names YX3606 first); MCP: then by leg id
    cancelled.sort(key=lambda x: (x["sched_dep_utc"], x["leg_id"]) if tie_by_id else x["sched_dep_utc"])
    for x in cancelled:
        x["downstream"].sort(key=lambda d: (d["hops"], d["sched_dep_utc"], d["leg_id"]))
    airports = sorted(row["airports"], key=lambda a: (a["km"], a["iata"]))
    return {"found": True, "airport": airport, "radius_km": radius_km, "from": frm, "to": to,
            "airports": airports, "cancelled": cancelled}


def _g(x):
    return f"{float(x):g}"


def blast_text(r):
    n, k = len(r["airports"]), len(r["cancelled"])
    lines = [f"{r['airport']} within {_g(r['radius_km'])} km: {n} airport{'s' if n != 1 else ''}; "
             f"{k} departure{'s' if k != 1 else ''} cancelled {r['from']}→{r['to']}"]
    for x in r["cancelled"]:
        d = x["downstream"]
        hops = max((y["hops"] for y in d), default=0)
        lines.append(f"  {x['leg_id']} {x['origin']} {x['sched_dep_utc']} cancelled "
                     f"({CODE.get(x['cancel_code'], x['cancel_code'])}); "
                     + (f"{len(d)} downstream legs in 1-{hops} hops" if d else "0 downstream legs"))
        for y in d[:10]:
            lines.append(f"    +{y['hops']} {y['leg_id']} {y['origin']}→{y['dest']} {y['sched_dep_utc']}")
    return "\n".join(lines)
