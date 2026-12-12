"""Export bundles/demo.rl to web/data/demo.json(.gz) for the page (design notes 04-build-pipeline.md §5).

The statements and column lists are verbatim from the spec. The original read the bundle through the Relate CLI
(`relate --mode jsonl`); this reads it through the Python binding, read-only, with the same statements."""
import datetime as dt
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

import relate

LEG_COLS = [
    "id", "date", "carrier", "flight", "tail", "origin", "dest",
    "sched_dep_utc", "sched_arr_utc", "dep_utc", "arr_utc", "dep_delay", "arr_delay",
    "cancelled", "cancel_code", "diverted",
    "late_aircraft_min", "carrier_min", "weather_min", "nas_min", "security_min",
]

QUERIES = {
    "airports": """MATCH (a:Airport)
RETURN a.iata AS iata, a.name AS name, a.state AS state, a.tz AS tz,
       a.loc.latitude AS lat, a.loc.longitude AS lon ORDER BY iata""",
    "legs": "MATCH (l:Leg) RETURN " + ", ".join(
        f"toString(l.{c}) AS {c}" if c.endswith("_utc") or c == "date" else f"l.{c} AS {c}" for c in LEG_COLS
    ) + " ORDER BY sched_dep_utc, id",
    "next": """MATCH (a:Leg)-[r:NEXT_ON_TAIL]->(b:Leg)
RETURN a.id AS a, b.id AS b, r.gap_min AS gap ORDER BY a""",
    # The dimensions beyond the rotation (BLUEPRINT.md); FLOWN_BY and OPERATED_BY are rebuilt from the leg rows.
    "aircraft": "MATCH (a:Aircraft) RETURN a.tail AS tail, a.year_mfr AS year_mfr, a.model AS model, a.model_code AS model_code ORDER BY tail",
    "models": """MATCH (m:AircraftModel)
RETURN m.code AS code, m.mfr AS mfr, m.model AS model, m.type_aircraft AS type_aircraft, m.type_engine AS type_engine,
       m.engines AS engines, m.seats AS seats ORDER BY code""",
    "carriers": "MATCH (c:Carrier) RETURN c.code AS code, c.name AS name ORDER BY code",
    "marketed": "MATCH (l:Leg)-[m:MARKETED_BY]->(c:Carrier) RETURN l.id AS a, c.code AS b, m.flight AS c ORDER BY a",
    "banks": """MATCH (b:Bank)
RETURN b.id AS id, b.carrier AS carrier, b.airport AS airport, toString(b.date) AS date, b.seq AS seq,
       toString(b.dep_first_utc) AS dep_first_utc, toString(b.dep_last_utc) AS dep_last_utc,
       b.departures AS departures, b.arrivals AS arrivals ORDER BY id""",
    "weather": """MATCH (w:WeatherHour)
RETURN w.id AS id, w.airport AS airport, toString(w.hour_utc) AS hour_utc, w.obs AS obs, w.vis_sm AS vis_sm,
       w.ceiling_ft AS ceiling_ft, w.wind_kt AS wind_kt, w.gust_kt AS gust_kt, w.wx AS wx, w.flight_cat AS flight_cat
ORDER BY id""",
    **{k: f"MATCH (l:Leg)-[:{rel}]->(x:{lab}) RETURN l.id AS a, x.id AS b ORDER BY a"
       for k, rel, lab in (("departs_in", "DEPARTS_IN", "Bank"), ("arrives_in", "ARRIVES_IN", "Bank"),
                           ("dep_weather", "DEP_WEATHER", "WeatherHour"), ("arr_weather", "ARR_WEATHER", "WeatherHour"))},
    # FAA ATCSCC ground stops and GDPs (BLUEPRINT.md), with the ARTCCs of the airports and scopes.
    "artccs": "MATCH (c:ARTCC) RETURN c.code AS code, c.name AS name ORDER BY code",
    "in_artcc": "MATCH (x:Airport)-[:IN_ARTCC]->(c:ARTCC) RETURN x.iata AS a, c.code AS b ORDER BY a",
    "advisories": """MATCH (x:Advisory)
RETURN x.id AS id, x.num AS num, toString(x.date) AS date, x.type AS type, x.action AS action, x.ctl_element AS ctl_element,
       toString(x.start_utc) AS start_utc, toString(x.end_utc) AS end_utc, toString(x.planned_end_utc) AS planned_end_utc,
       toString(x.issued_utc) AS issued_utc, x.reason_category AS reason_category, x.reason_text AS reason_text,
       x.total_delay AS total_delay, x.max_delay AS max_delay, x.avg_delay AS avg_delay, x.program_rate AS program_rate,
       x.scope_raw AS scope_raw, x.scope_tier AS scope_tier, x.scope_nm AS scope_nm, x.scope_parsed AS scope_parsed
ORDER BY id""",
    **{k: f"MATCH (x:Advisory)-[:{rel}]->(y:{lab}) RETURN x.id AS a, y.{key} AS b ORDER BY a, b"
       for k, rel, lab, key in (("targets", "TARGETS", "Airport", "iata"), ("scopes_artcc", "SCOPES", "ARTCC", "code"),
                                ("scopes_airport", "SCOPES", "Airport", "iata"), ("revises", "REVISES", "Advisory", "id"),
                                ("cancels", "CANCELS", "Advisory", "id"))},
    "under_advisory": "MATCH (l:Leg)-[u:UNDER_ADVISORY]->(x:Advisory) RETURN l.id AS a, x.id AS b, u.basis AS c ORDER BY a, b",
    "waited_during": "MATCH (l:Leg)-[w:WAITED_DURING]->(x:Advisory) RETURN l.id AS a, x.id AS b, w.overlap_min AS c ORDER BY a, b",
    # TailChain's own verdicts (tailchain/decisions.py): derived Decision nodes, one per late or cancelled leg, keyed by
    # the asked leg (the loader rebuilds id 'why:<leg>' and at = the leg's scheduled departure); decision_meta holds
    # the fields every Decision shares.
    "decisions": """MATCH (d:Decision)-[:ABOUT]->(l:Leg)
RETURN l.id AS leg, d.verdict AS verdict, d.cause AS cause, d.root_cause_min AS root_cause_min, d.hops AS hops,
       d.span_min AS span_min, d.confidence AS confidence, d.needs_judgment AS needs_judgment, d.rules_agree AS rules_agree,
       d.qpp_agrees AS qpp_agrees, d.end AS end ORDER BY leg""",
    "rooted_at": "MATCH (d:Decision)-[:ABOUT]->(l:Leg), (d)-[:ROOTED_AT]->(r:Leg) RETURN l.id AS a, r.id AS b ORDER BY a",
    "via": "MATCH (d:Decision)-[:ABOUT]->(l:Leg), (d)-[v:VIA]->(u:Leg) RETURN l.id AS a, u.id AS b, v.hops AS c ORDER BY a, c",
    "cites": "MATCH (d:Decision)-[:ABOUT]->(l:Leg), (d)-[c:CITES]->(x:Advisory) RETURN l.id AS a, x.id AS b, c.overlap_min AS c ORDER BY a, b",
    "decision_meta": """MATCH (d:Decision)
RETURN DISTINCT d.method AS method, d.queries AS queries, d.query_hash AS query_hash, toString(d.computed_at) AS computed_at""",
    "events": """MATCH (e:Event)
RETURN e.id AS id, e.name AS name, e.kind AS kind,
       toString(e.start_utc) AS start_utc, toString(e.end_utc) AS end_utc,
       e.center.latitude AS lat, e.center.longitude AS lon, e.radius_km AS radius_km
ORDER BY start_utc""",
}

DIMS = ("aircraft", "models", "carriers", "marketed", "banks", "weather", "departs_in", "arrives_in", "dep_weather", "arr_weather",
        "artccs", "in_artcc", "advisories", "targets", "scopes_artcc", "scopes_airport", "revises", "cancels",
        "under_advisory",
        "waited_during", "decisions", "rooted_at", "via", "cites")


ROOT = Path(__file__).resolve().parent.parent.parent


def _plain(v):
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(v, dt.date):
        return v.isoformat()
    return v


def rows(cur, q):
    cur.execute(q)
    return [{k: _plain(v) for k, v in r.items()} for r in cur.fetchall()]


def cols_of(key):
    return re.findall(r"\bAS (\w+)", QUERIES[key].split("RETURN", 1)[1])


def fetched_date():
    lock = ROOT / "data" / "sources.lock.json"
    if lock.exists():
        dates = [v.get("fetched") for v in json.loads(lock.read_text())["sources"].values() if v.get("fetched")]
        if dates:
            return max(dates)
    return "2026-12-11"  # this build fetched every source on 2026-12-11 (no sources.lock.json yet)


def main(bundle=None, out=None):
    bundle = Path(bundle or ROOT / "bundles" / "demo.rl")
    out = Path(out or ROOT / "web" / "data" / "demo.json")
    cur = relate.connect(str(bundle), read_only=True).cursor()
    body = {}
    body["airports"] = rows(cur, QUERIES["airports"])
    legs = rows(cur, QUERIES["legs"])
    body["legs"] = {"cols": LEG_COLS, "rows": [[r[c] for c in LEG_COLS] for r in legs]}
    body["next"] = [[r["a"], r["b"], r["gap"]] for r in rows(cur, QUERIES["next"])]
    body["events"] = rows(cur, QUERIES["events"])
    for key in DIMS:
        cols = cols_of(key)
        body[key] = [[r[c] for c in cols] for r in rows(cur, QUERIES[key])]
    dm = rows(cur, QUERIES["decision_meta"])
    if len(dm) > 1:
        sys.exit("export: the Decisions disagree on their shared fields")
    body["decision_meta"] = dm[0] if dm else None
    version = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    dates = sorted({r["date"] for r in legs})
    meta = {"label": "Real data: BTS On-Time Performance, Sept 2026", "fetched": fetched_date(), "dates": dates,
            "version": version, "source": bundle.name}
    payload = json.dumps({"meta": meta, **body}, separators=(",", ":"), ensure_ascii=False).encode()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(payload)
    gz = out.with_suffix(".json.gz")
    gz.write_bytes(gzip.compress(payload, compresslevel=9, mtime=0))
    counts = {k: (len(v["rows"]) if isinstance(v, dict) and "rows" in v else len(v) if isinstance(v, list) else 1)
              for k, v in body.items()}
    print(f"wrote {gz.relative_to(ROOT)} ({gz.stat().st_size:,} bytes), version {version[:12]}")
    print(json.dumps(counts))


if __name__ == "__main__":
    main(*sys.argv[1:])
