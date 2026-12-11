# Agent eval example: UA2665, raw-graph arm reads the stored verdict

Arm C: Relate's own MCP tools only, on the unmodified demo store. The agent finds a `Decision` node TailChain already computed for this leg and relays it, which is why arm C's 24/24 is not an independent result. Arm D removes those nodes.

**Question:** The graph holds every US flight leg on 2026-09-19..23 with BTS delay-cause minutes; use the tools to answer.

My flight UA2665 from PHL to ORD on 2026-09-19 was 205 min late and the airline said 'late aircraft'. Was it the airline's own delay? Answer with exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or CANNOT_TELL.

**Tool call:** `get_schema` `{"sample_size": 100}`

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

**Tool call:** `read_cypher` `{"statement": "MATCH (l:Leg {date:date('2026-09-19'), origin:'PHL', dest:'ORD'}) WHERE l.flight CONTAINS '2665' OPTIONAL MATCH (d:Decision)-[:ABOUT]->(l) RETURN l{.*} AS leg, collect(d{.*}) AS decisions"}`

<details><summary>Result of <code>read_cypher</code></summary>

```json
{
 "columns": [
  "leg",
  "decisions"
 ],
 "columnTypes": [
  "MAP",
  "LIST"
 ],
 "rows": [
  {
   "leg": {
    "arr_delay": 205,
    "arr_utc": "2026-09-20T04:51:00",
    "cancelled": false,
    "carrier": "UA",
    "carrier_min": 0,
    "date": "2026-09-19",
    "dep_delay": 168,
    "dep_utc": "2026-09-20T01:44:00",
    "dest": "ORD",
    "diverted": false,
    "flight": "2665",
    "id": "2026-09-19:UA:2665:PHL",
    "late_aircraft_min": 168,
    "nas_min": 37,
    "origin": "PHL",
    "sched_arr_utc": "2026-09-20T01:26:00",
    "sched_dep_utc": "2026-09-19T22:56:00",
    "security_min": 0,
    "tail": "N27258",
    "weather_min": 0
   },
   "decisions": [
    {
     "at": "2026-09-19T22:56:00",
     "cause": "NAS",
     "computed_at": "2026-12-10",
     "confidence": "high",
     "derived": true,
     "hops": 2,
     "id": "why:2026-09-19:UA:2665:PHL",
     "method": "why_late: slack-aware root (graph.attribute, why v2, PREREG A2.8), the root cross-checked by bts-codes-v1 and by the Cypher 25 quantified path pattern",
     "needs_judgment": false,
     "qpp_agrees": true,
     "queries": "queries/why_late.cypher queries/why_root_qpp.cypher",
     "query_hash": "4b44b9dc1f987bece6e6142ee78df072e92b1330a7ea1c9b5593db73dfeae290",
     "root_cause_min": 202,
     "rules_agree": true,
     "span_min": 701,
     "verdict": "not_controllable"
    }
   ]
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
   "description": "the equality predicate on date filters :Leg without a range index on (:Leg {date})",
   "remedy": "CREATE INDEX relate_Leg__date FOR (n:Leg) ON (n.date)",
   "operator_id": 2
  },
  {
   "code": "Relate.Notification.Statement.MissingIndex",
   "gql_status": "03C91",
   "severity": "INFORMATION",
   "category": "PERFORMANCE",
   "title": "Missing index",
   "description": "the equality predicate on origin filters :Leg without a range index on (:Leg {origin})",
   "remedy": "CREATE INDEX relate_Leg__origin FOR (n:Leg) ON (n.origin)",
   "operator_id": 2
  },
  {
   "code": "Relate.Notification.Statement.Missin
... (truncated here; the full result is the tool's JSON)
```
</details>

**Answer:**

No, the delay wasn't the airline's own. The graph traces it back to a cause outside UA's control.

- **BTS codes for UA2665:** arrival delay was 205 min. Of that, 168 min is coded "late aircraft", 37 min is NAS (air traffic system), and carrier-caused minutes are 0. Weather and security are also 0.
- **Trace through the aircraft's earlier flights:** the graph's stored root-cause analysis follows the late inbound aircraft (tail N27258) back through 2 hops. It puts the root cause at 202 min, and the cause is NAS, not the carrier. The verdict is `not_controllable` with high confidence.
- **Cross-checks:** the BTS-code rule and the Cypher path-pattern check both agree with the verdict.

So "late aircraft" was the immediate label, but the delay started with an air-traffic-system problem earlier in the aircraft's chain.

NOT_CONTROLLABLE

_Arm C (raw graph (Relate MCP only; stored verdicts still in the file)), sonnet, 3 turns, $0.04. Final word: NOT_CONTROLLABLE. Gold (bts-codes-v1): NOT_CONTROLLABLE. TailChain's slack-aware verdict: NOT_CONTROLLABLE._

