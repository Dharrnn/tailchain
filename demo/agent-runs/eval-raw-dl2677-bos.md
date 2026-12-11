# Agent eval example: DL2677, raw-graph arm walks the tail but lands on CANNOT_TELL

Arm D: Relate's own MCP tools only, on a copy of the demo store with TailChain's stored verdicts deleted. The agent wrote its own Cypher and walked `NEXT_ON_TAIL`; the gold (hard rule bts-codes-v1) says NOT_CONTROLLABLE.

**Question:** The graph holds every US flight leg on 2026-09-19..23 with BTS delay-cause minutes; use the tools to answer.

My flight DL2677 from BOS to BNA on 2026-09-20 was 132 min late and the airline said 'late aircraft'. Was it the airline's own delay? Answer with exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or CANNOT_TELL.

**Tool call:** `get_schema` `{"sample_size": 200}`

<details><summary>Result of <code>get_schema</code></summary>

```json
{
 "ARTCC": {
  "type": "node",
  "count": 27,
  "properties": {
   "code": {
    "type": "String"
   },
   "name": {
    "type": "String"
   }
  }
 },
 "Advisory": {
  "type": "node",
  "count": 199,
  "properties": {
   "action": {
    "type": "String"
   },
   "avg_delay": {
    "type": "Integer"
   },
   "ctl_element": {
    "type": "String"
   },
   "date": {
    "type": "Temporal"
   },
   "end_utc": {
    "type": "Temporal"
   },
   "id": {
    "type": "String"
   },
   "issued_utc": {
    "type": "Temporal"
   },
   "max_delay": {
    "type": "Integer"
   },
   "num": {
    "type": "Integer"
   },
   "planned_end_utc": {
    "type": "Temporal"
   },
   "program_rate": {
    "type": "String"
   },
   "reason_category": {
    "type": "String"
   },
   "reason_text": {
    "type": "String"
   },
   "scope_nm": {
    "type": "Integer"
   },
   "scope_parsed": {
    "type": "Boolean"
   },
   "scope_raw": {
    "type": "String"
   },
   "start_utc": {
    "type": "Temporal"
   },
   "text": {
    "type": "String"
   },
   "type": {
    "type": "String"
   },
   "scope_tier": {
    "type": "String"
   },
   "total_delay": {
    "type": "Integer"
   }
  },
  "relationships": {
   "SCOPES": {
    "direction": "out",
    "labels": [
     "Airport"
    ]
   },
   "TARGETS": {
    "direction": "out",
    "labels": [
     "Airport"
    ]
   }
  }
 },
 "Aircraft": {
  "type": "node",
  "count": 5224,
  "properties": {
   "tail": {
    "type": "String"
   }
  }
 },
 "Airport": {
  "type": "node",
  "count": 349,
  "properties": {
   "city": {
    "type": "String"
   },
   "iata": {
    "type": "String"
   },
   "loc": {
    "type": "Point"
   },
   "name": {
    "type": "String"
   },
   "state": {
    "type": "String"
   },
   "text": {
    "type": "String"
   },
   "tz": {
    "type": "String"
   }
  },
  "relationships": {
   "HAS_WEATHER": {
    "direction": "out",
    "labels": [
     "WeatherHour"
    ]
   },
   "IN_ARTCC": {
    "direction": "out",
    "labels": [
     "ARTCC"
    ]
   }
  }
 },
 "Bank": {
  "type": "node",
  "count": 4304,
  "properties": {
   "airport": {
    "type": "String"
   },
   "arrivals": {
    "type": "Integer"
   },
   "carrier": {
    "type": "String"
   },
   "date": {
    "type": "Temporal"
   },
   "dep_first_utc": {
    "type": "Temporal"
   },
   "dep_last_utc": {
    "type": "Temporal"
   },
   "departures": {
    "type": "Integer"
   },
   "id": {
    "type": "String"
   },
   "seq": {
    "type": "Integer"
   }
  },
 
... (truncated here; the full result is the tool's JSON)
```
</details>

**Tool call:** `read_cypher` `{"statement": "MATCH (l:Leg {origin:'BOS',dest:'BNA',date:date('2026-09-20')}) WHERE l.flight CONTAINS '2677' RETURN l{.*} AS l"}`

<details><summary>Result of <code>read_cypher</code></summary>

```json
{
 "columns": [
  "l"
 ],
 "columnTypes": [
  "MAP"
 ],
 "rows": [
  {
   "l": {
    "arr_delay": 132,
    "arr_utc": "2026-09-20T23:41:00",
    "cancelled": false,
    "carrier": "DL",
    "carrier_min": 0,
    "date": "2026-09-20",
    "dep_delay": 114,
    "dep_utc": "2026-09-20T20:34:00",
    "dest": "BNA",
    "diverted": false,
    "flight": "2677",
    "id": "2026-09-20:DL:2677:BOS",
    "late_aircraft_min": 114,
    "nas_min": 18,
    "origin": "BOS",
    "sched_arr_utc": "2026-09-20T21:29:00",
    "sched_dep_utc": "2026-09-20T18:40:00",
    "security_min": 0,
    "tail": "N314DU",
    "weather_min": 0
   }
  }
 ],
 "stats": {
  "nodes_created": 0,
  "nodes_deleted": 0,
  "relationships_created": 0,
  "relationships_deleted": 0,
  "properties_set": 0,
  "labels_added": 0,
  "labels_removed": 0,
  "indexes_added": 0,
  "indexes_removed": 0,
  "constraints_added": 0,
  "constraints_removed": 0
 },
 "notifications": [
  {
   "code": "Relate.Notification.Statement.MissingIndex",
   "gql_status": "03C91",
   "severity": "INFORMATION",
   "category": "PERFORMANCE",
   "title": "Missing index",
   "description": "the equality predicate on origin filters :Leg without a range index on (:Leg {origin})",
   "remedy": "CREATE INDEX relate_Leg__origin FOR (n:Leg) ON (n.origin)",
   "operator_id": 1
  },
  {
   "code": "Relate.Notification.Statement.MissingIndex",
   "gql_status": "03C91",
   "severity": "INFORMATION",
   "category": "PERFORMANCE",
   "title": "Missing index",
   "description": "the equality predicate on dest filters :Leg without a range index on (:Leg {dest})",
   "remedy": "CREATE INDEX relate_Leg__dest FOR (n:Leg) ON (n.dest)",
   "operator_id": 1
  },
  {
   "code": "Relate.Notification.Statement.MissingIndex",
   "gql_status": "03C91",
   "severity": "INFORMATION",
   "category": "PERFORMANCE",
   "title": "Missing index",
   "description": "the equality predicate on date filters :Leg without a range index on (:Leg {date})",
   "remedy": "CREATE INDEX relate_Leg__date FOR (n:Leg) ON (n.date)",
   "operator_id": 1
  }
 ],
 "elapsed_ms": 41.200374999999994,
 "parse_ms": 0.041582999999999995,
 "plan_ms": 0.029167000000000002,
 "execute_ms": 41.116875,
 "lex_parse_ms": 0.0077919999999999994,
 "rewrite_ms": 0.001666,
 "lower_ms": 0.017834,
 "result_generation_ms": 0.000292,
 "plan_cache": "miss",
 "error": null,
 "plan": {
  "schema": "relate.plan/v1",
  "profiled": false,
  "statement": "MATCH (l:Leg {origin:'BOS',dest:'BNA',date:date('2026-09-
... (truncated here; the full result is the tool's JSON)
```
</details>

**Tool call:** `read_cypher` `{"statement": "MATCH (p:Leg)-[r:NEXT_ON_TAIL*1..6]->(l:Leg {id:'2026-09-20:DL:2677:BOS'}) RETURN p.id, p.origin, p.dest, p.sched_dep_utc, p.dep_delay, p.arr_delay, p.carrier_min, p.late_aircraft_min, p.nas_min, p.weather_min, p.security_min, p.cancelled, size(r) AS d ORDER BY d"}`

<details><summary>Result of <code>read_cypher</code></summary>

```json
{
 "columns": [
  "p.id",
  "p.origin",
  "p.dest",
  "p.sched_dep_utc",
  "p.dep_delay",
  "p.arr_delay",
  "p.carrier_min",
  "p.late_aircraft_min",
  "p.nas_min",
  "p.weather_min",
  "p.security_min",
  "p.cancelled",
  "d"
 ],
 "columnTypes": [
  "STRING",
  "STRING",
  "STRING",
  "DATETIME",
  "INTEGER",
  "INTEGER",
  "INTEGER",
  "INTEGER",
  "INTEGER",
  "INTEGER",
  "INTEGER",
  "BOOLEAN",
  "INTEGER"
 ],
 "rows": [
  {
   "p.id": "2026-09-20:DL:2141:BNA",
   "p.origin": "BNA",
   "p.dest": "BOS",
   "p.sched_dep_utc": "2026-09-20T16:20:00",
   "p.dep_delay": 29,
   "p.arr_delay": 44,
   "p.carrier_min": 0,
   "p.late_aircraft_min": 0,
   "p.nas_min": 44,
   "p.weather_min": 0,
   "p.security_min": 0,
   "p.cancelled": false,
   "d": 1
  },
  {
   "p.id": "2026-09-20:DL:2141:BOS",
   "p.origin": "BOS",
   "p.dest": "BNA",
   "p.sched_dep_utc": "2026-09-20T12:20:00",
   "p.dep_delay": -9,
   "p.arr_delay": -2,
   "p.carrier_min": null,
   "p.late_aircraft_min": null,
   "p.nas_min": null,
   "p.weather_min": null,
   "p.security_min": null,
   "p.cancelled": false,
   "d": 2
  },
  {
   "p.id": "2026-09-19:DL:816:SAT",
   "p.origin": "SAT",
   "p.dest": "BOS",
   "p.sched_dep_utc": "2026-09-19T18:35:00",
   "p.dep_delay": 0,
   "p.arr_delay": -3,
   "p.carrier_min": null,
   "p.late_aircraft_min": null,
   "p.nas_min": null,
   "p.weather_min": null,
   "p.security_min": null,
   "p.cancelled": false,
   "d": 3
  },
  {
   "p.id": "2026-09-19:DL:816:BOS",
   "p.origin": "BOS",
   "p.dest": "SAT",
   "p.sched_dep_utc": "2026-09-19T13:15:00",
   "p.dep_delay": -6,
   "p.arr_delay": -18,
   "p.carrier_min": null,
   "p.late_aircraft_min": null,
   "p.nas_min": null,
   "p.weather_min": null,
   "p.security_min": null,
   "p.cancelled": false,
   "d": 4
  }
 ],
 "stats": {
  "nodes_created": 0,
  "nodes_deleted": 0,
  "relationships_created": 0,
  "relationships_deleted": 0,
  "properties_set": 0,
  "labels_added": 0,
  "labels_removed": 0,
  "indexes_added": 0,
  "indexes_removed": 0,
  "constraints_added": 0,
  "constraints_removed": 0
 },
 "notifications": [],
 "elapsed_ms": 486.90250000000003,
 "parse_ms": 0.118333,
 "plan_ms": 0.07975,
 "execute_ms": 486.679709,
 "lex_parse_ms": 0.024958,
 "rewrite_ms": 0.003167,
 "lower_ms": 0.058667,
 "result_generation_ms": 0.000375,
 "plan_cache": "miss",
 "error": null,
 "plan": {
  "schema": "relate.plan/v1",
  "profiled": false,
  "statement": "MATCH (p:Leg)-[r:NEXT_ON_TAIL*1..6]->(l:Leg {id:'2026-09-20:D
... (truncated here; the full result is the tool's JSON)
```
</details>

**Tool call:** `read_cypher` `{"statement": "MATCH (p:Leg {id:'2026-09-20:DL:2141:BNA'})-[r:NEXT_ON_TAIL]->(l:Leg) RETURN p.sched_arr_utc, p.arr_utc, p.tail, l.id, l.sched_dep_utc, l.dep_utc, r.gap_min"}`

<details><summary>Result of <code>read_cypher</code></summary>

```json
{
 "columns": [
  "p.sched_arr_utc",
  "p.arr_utc",
  "p.tail",
  "l.id",
  "l.sched_dep_utc",
  "l.dep_utc",
  "r.gap_min"
 ],
 "columnTypes": [
  "DATETIME",
  "DATETIME",
  "STRING",
  "STRING",
  "DATETIME",
  "DATETIME",
  "INTEGER"
 ],
 "rows": [
  {
   "p.sched_arr_utc": "2026-09-20T19:05:00",
   "p.arr_utc": "2026-09-20T19:49:00",
   "p.tail": "N314DU",
   "l.id": "2026-09-20:DL:2677:BOS",
   "l.sched_dep_utc": "2026-09-20T18:40:00",
   "l.dep_utc": "2026-09-20T20:34:00",
   "r.gap_min": -25
  }
 ],
 "stats": {
  "nodes_created": 0,
  "nodes_deleted": 0,
  "relationships_created": 0,
  "relationships_deleted": 0,
  "properties_set": 0,
  "labels_added": 0,
  "labels_removed": 0,
  "indexes_added": 0,
  "indexes_removed": 0,
  "constraints_added": 0,
  "constraints_removed": 0
 },
 "notifications": [],
 "elapsed_ms": 0.21525,
 "parse_ms": 0.032375,
 "plan_ms": 0.021667000000000002,
 "execute_ms": 0.150709,
 "lex_parse_ms": 0.005667,
 "rewrite_ms": 0.000792,
 "lower_ms": 0.013458000000000001,
 "result_generation_ms": 0.0005,
 "plan_cache": "miss",
 "error": null,
 "plan": {
  "schema": "relate.plan/v1",
  "profiled": false,
  "statement": "MATCH (p:Leg {id:'2026-09-20:DL:2141:BNA'})-[r:NEXT_ON_TAIL]->(l:Leg) RETURN p.sched_arr_utc, p.arr_utc, p.tail, l.id, l.sched_dep_utc, l.dep_utc, r.gap_min",
  "root": {
   "operator": "ProduceResults",
   "details": "7 item(s)",
   "identifiers": [],
   "estimated_rows": null,
   "estimate_provenance": null,
   "actual": null,
   "fused_into": null,
   "fused_metrics": null,
   "body_of": null,
   "children": [
    {
     "operator": "NodeIndexSeek",
     "details": "RANGE INDEX p:Leg(id) WHERE id = '2026-09-20:DL:2141:BNA', (p:Leg)-[r:NEXT_ON_TAIL]->(l:Leg), strategy: MorselPipeline",
     "identifiers": [],
     "estimated_rows": 1,
     "estimate_provenance": "measured",
     "actual": null,
     "fused_into": null,
     "fused_metrics": null,
     "body_of": null,
     "children": [
      {
       "operator": "NodeIndexSeek",
       "details": "RANGE INDEX p:Leg(id) WHERE id = '2026-09-20:DL:2141:BNA'",
       "identifiers": [],
       "estimated_rows": 1,
       "estimate_provenance": "measured",
       "actual": null,
       "fused_into": 1,
       "fused_metrics": null,
       "body_of": null,
       "children": [],
       "warnings": []
      },
      {
       "operator": "Expand",
       "details": "(p:Leg)-[r:NEXT_ON_TAIL]->(l:Leg)",
       "identifiers": [],
       "estimated_rows": 1,
       "estimate
... (truncated here; the full result is the tool's JSON)
```
</details>

**Answer:**

I can't tell from this data. The upstream delay was outside the airline's control, but it explains only part of the 132 minutes, and the aircraft's schedule doesn't add up.

**DL2677 (BOS→BNA, 2026-09-20)**
- It left 114 min late and arrived 132 min late.
- BTS attributes 114 min to late aircraft and 18 min to NAS (the air traffic system). Carrier, weather and security are all 0.

**The inbound flight on the same aircraft (N314DU)**
- This was DL2141 from BNA to BOS. It arrived 44 min late, and BTS attributes all 44 min to NAS, which is not controllable by the airline.
- It landed at 19:49 UTC, and DL2677 pushed back at 20:34 UTC. That's a 45-min turnaround, which is normal.

**Why I can't call it**
- **Only 44 of the 114 minutes trace back to a non-controllable cause.** The upstream delay was NAS, but it accounts for far less than the 114 min labeled "late aircraft."
- **The schedule was infeasible.** DL2141 was scheduled to arrive at 19:05 UTC, but DL2677 was scheduled to leave at 18:40 UTC. That is 25 min *before* the aircraft was due to land.
  - A schedule that couldn't work was set by the airline, so it points toward controllable.
  - It may instead be a data artifact in the tail linkage, so I can't rely on it either way.
- **The earlier legs on this tail show no delay.** The two before DL2141 were on time or early.

CANNOT_TELL

_Arm D (raw graph, stored verdicts removed), sonnet, 5 turns, $0.05. Final word: CANNOT_TELL. Gold (bts-codes-v1): NOT_CONTROLLABLE. TailChain's slack-aware verdict: NOT_CONTROLLABLE._

