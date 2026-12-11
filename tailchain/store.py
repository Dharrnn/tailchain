"""Write legs and their dimensions into a Relate store (03-graph-model.md; 04-build-pipeline.md)."""
from __future__ import annotations

import time
from pathlib import Path

import relate

BATCH = 5000

LEG_PROPS = ("id", "date", "carrier", "flight", "tail", "origin", "dest", "sched_dep_utc", "sched_arr_utc",
             "dep_utc", "arr_utc", "dep_delay", "arr_delay", "cancelled", "cancel_code", "diverted",
             "late_aircraft_min", "carrier_min", "weather_min", "nas_min", "security_min")

INDEXES = (
    "CREATE INDEX import_Leg_id IF NOT EXISTS FOR (l:Leg) ON (l.id)",
    "CREATE INDEX import_Airport_iata IF NOT EXISTS FOR (a:Airport) ON (a.iata)",
    "CREATE INDEX import_Aircraft_tail IF NOT EXISTS FOR (a:Aircraft) ON (a.tail)",
    "CREATE INDEX import_Carrier_code IF NOT EXISTS FOR (c:Carrier) ON (c.code)",
    "CREATE INDEX import_Bank_id IF NOT EXISTS FOR (b:Bank) ON (b.id)",
    "CREATE INDEX import_WeatherHour_id IF NOT EXISTS FOR (w:WeatherHour) ON (w.id)",
    "CREATE INDEX import_ARTCC_code IF NOT EXISTS FOR (c:ARTCC) ON (c.code)",
    "CREATE INDEX import_Advisory_id IF NOT EXISTS FOR (x:Advisory) ON (x.id)",
    "CREATE INDEX leg_tail IF NOT EXISTS FOR (l:Leg) ON (l.tail)",
    "CREATE POINT INDEX airport_loc IF NOT EXISTS FOR (a:Airport) ON (a.loc)",
)

_T = lambda k: f"CASE WHEN r.{k} IS NULL THEN null ELSE localdatetime(r.{k}) END"


def _batched(cur, query, rows, **params):
    for i in range(0, len(rows), BATCH):
        cur.execute(query, {"rows": rows[i:i + BATCH], **params})


def write_store(path: Path, *, legs, airports, links, carriers, marketed, banks=(), departs_in=None,
                arrives_in=None, faa=None, weather=None, log=print):
    """Create a fresh store at `path` (a .rl file) from the parts. Returns label/relationship counts."""
    path = Path(path)
    if path.exists():
        path.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    conn = relate.connect(str(path))
    cur = conn.cursor()
    for q in INDEXES:
        cur.execute(q)
    used_air = sorted({l["origin"] for l in legs} | {l["dest"] for l in legs})
    _batched(cur, """UNWIND $rows AS r CREATE (:Airport {iata: r.iata, name: r.name, state: r.state, tz: r.tz,
                     city: r.city, loc: point({latitude: r.lat, longitude: r.lon})})""",
             [{"iata": a, **airports[a]} for a in used_air])
    used_car = sorted({l["carrier"] for l in legs} | {m[0] for m in marketed.values()})
    _batched(cur, "UNWIND $rows AS r CREATE (:Carrier {code: r.code, name: r.name})",
             [{"code": c, "name": carriers.get(c)} for c in used_car])
    tails = sorted({l["tail"] for l in legs if l["tail"]})
    _batched(cur, "UNWIND $rows AS r CREATE (:Aircraft {tail: r})", tails)
    leg_rows = [{k: l[k] for k in LEG_PROPS} for l in legs]
    _batched(cur, f"""UNWIND $rows AS r CREATE (:Leg {{id: r.id, date: date(r.date), carrier: r.carrier,
        flight: r.flight, tail: r.tail, origin: r.origin, dest: r.dest, sched_dep_utc: {_T('sched_dep_utc')},
        sched_arr_utc: {_T('sched_arr_utc')}, dep_utc: {_T('dep_utc')}, arr_utc: {_T('arr_utc')},
        dep_delay: r.dep_delay, arr_delay: r.arr_delay, cancelled: r.cancelled, cancel_code: r.cancel_code,
        diverted: r.diverted, late_aircraft_min: r.late_aircraft_min, carrier_min: r.carrier_min,
        weather_min: r.weather_min, nas_min: r.nas_min, security_min: r.security_min}})""", leg_rows)
    log(f"  nodes written in {time.time() - t0:.1f}s")
    ids = [{"id": l["id"], "o": l["origin"], "d": l["dest"], "c": l["carrier"], "t": l["tail"]} for l in legs]
    _batched(cur, """UNWIND $rows AS r MATCH (l:Leg {id: r.id}) MATCH (o:Airport {iata: r.o})
                     MATCH (d:Airport {iata: r.d}) MATCH (c:Carrier {code: r.c})
                     CREATE (l)-[:FROM]->(o), (l)-[:TO]->(d), (l)-[:OPERATED_BY]->(c)""", ids)
    _batched(cur, """UNWIND $rows AS r MATCH (l:Leg {id: r.id}) MATCH (a:Aircraft {tail: r.t})
                     CREATE (l)-[:FLOWN_BY]->(a)""", [r for r in ids if r["t"]])
    _batched(cur, """UNWIND $rows AS r MATCH (a:Leg {id: r[0]}) MATCH (b:Leg {id: r[1]})
                     CREATE (a)-[:NEXT_ON_TAIL {gap_min: r[2]}]->(b)""", [list(x) for x in links])
    _batched(cur, """UNWIND $rows AS r MATCH (l:Leg {id: r[0]}) MATCH (c:Carrier {code: r[1]})
                     CREATE (l)-[:MARKETED_BY {flight: r[2]}]->(c)""",
             [[k, v[0], v[1]] for k, v in sorted(marketed.items())])
    if banks:
        _batched(cur, """UNWIND $rows AS r MATCH (a:Airport {iata: r.airport}) MATCH (c:Carrier {code: r.carrier})
            CREATE (b:Bank {id: r.id, carrier: r.carrier, airport: r.airport, date: date(r.date), seq: r.seq,
                            dep_first_utc: localdatetime(r.dep_first_utc), dep_last_utc: localdatetime(r.dep_last_utc),
                            departures: r.departures, arrivals: r.arrivals})
            CREATE (b)-[:AT_HUB]->(a), (b)-[:BANK_OF]->(c)""", list(banks))
        for rel, m in (("DEPARTS_IN", departs_in or {}), ("ARRIVES_IN", arrives_in or {})):
            _batched(cur, f"""UNWIND $rows AS r MATCH (l:Leg {{id: r[0]}}) MATCH (b:Bank {{id: r[1]}})
                              CREATE (l)-[:{rel}]->(b)""", [[k, v] for k, v in sorted(m.items())])
    if faa:
        write_faa(cur, faa)
    if weather:
        write_weather(cur, weather)
    write_search_text(cur)
    conn.commit()
    counts = store_counts(cur)
    conn.close()
    log(f"  store written in {time.time() - t0:.1f}s")
    return counts


def write_faa(cur, faa):
    """Advisories, ARTCCs and their links from data/derived/faa_demo.json (02 §5, §7)."""
    _batched(cur, "UNWIND $rows AS r CREATE (:ARTCC {code: r[0], name: r[1]})", faa["artccs"])
    _batched(cur, """UNWIND $rows AS r MATCH (a:Airport {iata: r[0]}) MATCH (c:ARTCC {code: r[1]})
                     CREATE (a)-[:IN_ARTCC]->(c)""", [[k, v] for k, v in sorted(faa["artcc_of"].items())])
    tprops = ("date",)
    lprops = ("start_utc", "end_utc", "planned_end_utc", "issued_utc")
    sets = ", ".join(
        f"{k}: " + (f"date(r.{k})" if k in tprops else _T(k) if k in lprops else f"r.{k}")
        for k in faa["advisories"][0].keys()) if faa["advisories"] else ""
    if sets:
        _batched(cur, f"UNWIND $rows AS r CREATE (:Advisory {{{sets}}})", faa["advisories"])
    for key, q in (
        ("revises", "MATCH (a:Advisory {id: r[0]}) MATCH (b:Advisory {id: r[1]}) CREATE (a)-[:REVISES]->(b)"),
        ("cancels", "MATCH (a:Advisory {id: r[0]}) MATCH (b:Advisory {id: r[1]}) CREATE (a)-[:CANCELS]->(b)"),
        ("targets", "MATCH (a:Advisory {id: r[0]}) MATCH (b:Airport {iata: r[1]}) CREATE (a)-[:TARGETS]->(b)"),
        ("scopes_artcc", "MATCH (a:Advisory {id: r[0]}) MATCH (b:ARTCC {code: r[1]}) CREATE (a)-[:SCOPES]->(b)"),
        ("scopes_airport", "MATCH (a:Advisory {id: r[0]}) MATCH (b:Airport {iata: r[1]}) CREATE (a)-[:SCOPES]->(b)"),
        ("under_advisory", "MATCH (l:Leg {id: r[0]}) MATCH (x:Advisory {id: r[1]}) "
                           "CREATE (l)-[:UNDER_ADVISORY {basis: r[2]}]->(x)"),
        ("waited_during", "MATCH (l:Leg {id: r[0]}) MATCH (x:Advisory {id: r[1]}) "
                          "CREATE (l)-[:WAITED_DURING {overlap_min: r[2]}]->(x)"),
    ):
        _batched(cur, "UNWIND $rows AS r " + q, faa.get(key) or [])


def write_weather(cur, w):
    """WeatherHour nodes and their links from data/derived/weather_demo.json (02 §5)."""
    _batched(cur, """UNWIND $rows AS r CREATE (:WeatherHour {id: r.id, airport: r.airport,
        hour_utc: localdatetime(r.hour_utc), obs: r.obs, vis_sm: r.vis_sm, ceiling_ft: r.ceiling_ft,
        wind_kt: r.wind_kt, gust_kt: r.gust_kt, wx: r.wx, flight_cat: r.flight_cat})""", w["weather"])
    for key, q in (
        ("has_weather", "MATCH (a:Airport {iata: r[0]}) MATCH (h:WeatherHour {id: r[1]}) CREATE (a)-[:HAS_WEATHER]->(h)"),
        ("dep_weather", "MATCH (l:Leg {id: r[0]}) MATCH (h:WeatherHour {id: r[1]}) CREATE (l)-[:DEP_WEATHER]->(h)"),
        ("arr_weather", "MATCH (l:Leg {id: r[0]}) MATCH (h:WeatherHour {id: r[1]}) CREATE (l)-[:ARR_WEATHER]->(h)"),
    ):
        _batched(cur, "UNWIND $rows AS r " + q, w.get(key) or [])


TYPE_NAME = {"GS": "ground stop", "GDP": "ground delay program"}


def write_search_text(cur):
    """A `text` property and a FULLTEXT index on Airport and Advisory, for Cypher 25 SEARCH (queries/search_*.cypher).
    Advisory text = program type, control airport name and city, and the FAA reason, e.g.
    'ground stop DCA Ronald Reagan Washington National Airport Washington DC VOLUME'."""
    cur.execute("""MATCH (a:Airport)
        SET a.text = a.iata + ' ' + coalesce(a.name, '') + ' ' + coalesce(a.city, '') + ' ' + coalesce(a.state, '')""")
    cur.execute("""MATCH (x:Advisory) OPTIONAL MATCH (a:Airport {iata: x.ctl_element})
        SET x.text = CASE x.type WHEN 'GS' THEN 'ground stop' WHEN 'GDP' THEN 'ground delay program' ELSE x.type END
            + ' ' + x.ctl_element + ' ' + coalesce(a.name, '') + ' ' + coalesce(a.city, '') + ' '
            + coalesce(x.reason_category, '') + ' ' + coalesce(x.reason_text, '') + ' ' + coalesce(x.action, '')""")
    cur.execute("CREATE FULLTEXT INDEX airport_text IF NOT EXISTS FOR (a:Airport) ON EACH [a.text]")
    cur.execute("CREATE FULLTEXT INDEX advisory_text IF NOT EXISTS FOR (x:Advisory) ON EACH [x.text]")


def store_counts(cur):
    cur.execute("MATCH (n) UNWIND labels(n) AS l RETURN l AS label, count(*) AS n ORDER BY label")
    labels = {r["label"]: r["n"] for r in cur.fetchall()}
    cur.execute("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n ORDER BY t")
    rels = {r["t"]: r["n"] for r in cur.fetchall()}
    return {"labels": labels, "relationships": rels, "nodes": sum(labels.values()), "rels": sum(rels.values())}
