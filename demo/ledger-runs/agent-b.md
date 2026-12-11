# Judgment Ledger run: agent-b

**Question:** You are agent-b, one of three agents adjudicating, in a shared Judgment Ledger, the flight delays TailChain could not settle on its own. TailChain traces a late flight back along its aircraft to the leg where the delay started, by two rules: the soft slack-aware rule (TailChain's verdict; a scheduled turn can absorb an inbound delay) and the hard bts-codes-v1 rule (follows BTS's late-aircraft codes back). These Decisions are flagged needs_judgment: the rules disagree, or the walk stops before a cause.

Repeat up to 8 times: call open_judgments (limit 1); if claimed is empty, stop. For the claimed Decision, read its evidence (both rules' roots and verdicts, the path with BTS's own delay minutes per leg, where an untraced walk stops); call why_late or precedents only if you need more. Decide: controllable (the airline's own delay: carrier, or cancel code A), not_controllable (NAS, weather or security) or untraceable (this data cannot tell). Then call record_judgment with decision_id, verdict, confidence (0 to 1; lower it when the evidence is thin), a rationale of 2 to 4 sentences quoting BTS minutes and leg ids, and legs: the leg you hold the delay started on (role root), legs it passed through (role chain), others you relied on (role context). You may disagree with TailChain and with either rule; say why.

Finally call ledger_summary and end with three lines: how many you judged, how often you agreed with TailChain, and the case you were least sure of.

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:DL:607:JFK",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:24:48Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:DL:607:JFK",
    "tailchain": {
     "verdict": "not_controllable",
     "cause": "NAS",
     "confidence": "low",
     "rules_agree": false,
     "end": null,
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": "2026-09-21:DL:607:JFK",
      "cause": "NAS",
      "verdict": "not_controllable"
     },
     "hard": {
      "root_leg_id": "2026-09-20:DL:334:DTW",
      "cause": "carrier",
      "verdict": "controllable"
     }
    },
    "summary": "DL607 JFK→LAS arrived +19 min late; it started on this flight itself: an air-traffic (NAS) delay of 19 min, so it was not the airline's own delay (BTS: NAS).",
    "chain": [
     {
      "leg_id": "2026-09-21:DL:607:JFK",
      "role": "asked",
      "arr_delay": 19,
      "bts": "none",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:DL:607:JFK",
      "tail": "N6711M",
      "origin": "JFK",
      "dest": "LAS",
      "sched_dep_utc": "2026-09-21T11:30:00",
      "sched_arr_utc": "2026-09-21T16:59:00",
      "dep_delay": -3,
      "arr_delay": 19,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 19,
      "security_min": 0,
      "bts": "none"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-20:DL:795:LAS",
      "tail": "N6711M",
      "origin": "LAS",
      "dest": "JFK",
      "sched_dep_utc": "2026-09-20T19:22:00",
      "sched_arr_utc": "2026-09-21T00:40:00",
      "dep_delay": 73,
      "arr_delay": 47,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 47,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 47
     },
     {
      "hops": 2,
      "leg_id": "2026-09-20:DL:334:DTW",
      "tail": "N6711M",
      "origin": "DTW",
      "dest": "LAS",
      "sched_dep_utc": "2026-09-20T12:59:00",
      "sched_arr_utc": "2026-09-20T17:13:00",
      "dep_delay": 92,
      "arr_delay": 81,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 81,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 13,
      "absorbed_min": 68
     },
     {
      "hops": 3,
      "leg_id": "2026-09-19:DL:1070:PHX",
      "tail": "N6711M",
      "origin": "PHX",
      "dest": "DTW",
      "sched_dep_utc": "2026-09-19T17:57:00",
      "sched_arr_utc": "2026-09-19T21:41:00",
      "dep_delay": 1,
      "arr_delay": -6,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 4,
      "leg_id": "2026-09-19:DL:1070:DTW",
      "tail": "N6711M",
      "origin": "DTW",
      "dest": "PHX",
      "sched_dep_utc": "2026-09-19T12:40:00",
      "sched_arr_utc": "2026-09-19T16:47:00",
      "dep_delay": -1,
      "arr_delay": 13,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 5,
      "absorbed_min": 8
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:DL:607:JFK --json"
   }
  }
 ],
 "still_open": 11,
 "lock_wait_ms": 1609,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:DL:607:JFK", "verdict": "not_controllable", "confidence": 0.85, "rationale": "DL607 left JFK 3 min early (dep_delay -3) and arrived +19, and BTS codes all 19 min as NAS (nas_min 19, late_aircraft_min 0), so the delay started on this leg in flight. The hard rule's DL334 DTW root (carrier 81 min) is not credible: the aircraft sat overnight after DL795 LAS-JFK (arr 00:40Z, 47 min late), and DL607 departed about 11 h later. The inbound delay was fully absorbed (absorbed_min 47), and BTS assigns no late-aircraft minutes to DL607.", "legs": [{"leg_id": "2026-09-21:DL:607:JFK", "role": "root"}, {"leg_id": "2026-09-20:DL:795:LAS", "role": "context"}, {"leg_id": "2026-09-20:DL:334:DTW", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:DL:607:JFK",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:DL:607:JFK@agent-b#1",
 "seq": 1,
 "commit": 6,
 "at": "2026-12-11T17:14:57Z",
 "verdict": "not_controllable",
 "confidence": 0.85,
 "rationale": "DL607 left JFK 3 min early (dep_delay -3) and arrived +19, and BTS codes all 19 min as NAS (nas_min 19, late_aircraft_min 0), so the delay started on this leg in flight. The hard rule's DL334 DTW root (carrier 81 min) is not credible: the aircraft sat overnight after DL795 LAS-JFK (arr 00:40Z, 47 min late), and DL607 departed about 11 h later. The inbound delay was fully absorbed (absorbed_min 47), and BTS assigns no late-aircraft minutes to DL607.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1499,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:2355:DCA",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:25:07Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:AA:2355:DCA",
    "tailchain": {
     "verdict": "untraceable",
     "cause": null,
     "confidence": "low",
     "rules_agree": true,
     "end": "no_link",
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     }
    },
    "summary": "AA2355 DCA→DJT arrived +500 min late; BTS codes 500 min of it late aircraft, but this aircraft's previous leg in the data, AA2953 MEM→DCA (2026-09-21:AA:2953:MEM), does not connect to DCA (an aircraft swap or a conflicting tail record), so the trace ends there and this data cannot say whether the airline caused it.",
    "chain": [
     {
      "leg_id": "2026-09-21:AA:2355:DCA",
      "role": "asked",
      "arr_delay": 500,
      "bts": "disagrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:AA:2355:DCA",
      "tail": "N827AW",
      "origin": "DCA",
      "dest": "DJT",
      "sched_dep_utc": "2026-09-21T16:13:00",
      "sched_arr_utc": "2026-09-21T18:52:00",
      "dep_delay": 510,
      "arr_delay": 500,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 500,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "disagrees"
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:AA:2355:DCA --json"
   }
  }
 ],
 "still_open": 8,
 "lock_wait_ms": 8336,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:2355:DCA", "verdict": "untraceable", "confidence": 0.8, "rationale": "AA2355 DCA-DJT left 510 min late and arrived +500, all coded late aircraft (late_aircraft_min 500, carrier/NAS/weather 0). The only prior leg on N827AW, AA2953 MEM-DCA, does not connect to DCA, so it is a tail swap or conflicting record and the trace ends there (no_link). BTS says an earlier aircraft caused it but the data does not show which leg or why, so I can't assign a cause.", "legs": [{"leg_id": "2026-09-21:AA:2355:DCA", "role": "context"}, {"leg_id": "2026-09-21:AA:2953:MEM", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:2355:DCA",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:AA:2355:DCA@agent-b#1",
 "seq": 1,
 "commit": 14,
 "at": "2026-12-11T17:15:14Z",
 "verdict": "untraceable",
 "confidence": 0.8,
 "rationale": "AA2355 DCA-DJT left 510 min late and arrived +500, all coded late aircraft (late_aircraft_min 500, carrier/NAS/weather 0). The only prior leg on N827AW, AA2953 MEM-DCA, does not connect to DCA, so it is a tail swap or conflicting record and the trace ends there (no_link). BTS says an earlier aircraft caused it but the data does not show which leg or why, so I can't assign a cause.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 506,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:WN:786:BWI",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:25:16Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:WN:786:BWI",
    "tailchain": {
     "verdict": "untraceable",
     "cause": null,
     "confidence": "low",
     "rules_agree": true,
     "end": "inbound_uncoded",
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     }
    },
    "summary": "WN786 BWI→BNA arrived +52 min late; BTS codes 16 min of it late aircraft, but the inbound WN4321 ORF→BWI arrived +14 min (under 15 late), so the trace ends there and this data cannot say whether the airline caused it (BTS also codes 30 min NAS delay on this flight itself).",
    "chain": [
     {
      "leg_id": "2026-09-21:WN:786:BWI",
      "role": "asked",
      "arr_delay": 52,
      "bts": "disagrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:WN:786:BWI",
      "tail": "N7732A",
      "origin": "BWI",
      "dest": "BNA",
      "sched_dep_utc": "2026-09-21T18:55:00",
      "sched_arr_utc": "2026-09-21T20:45:00",
      "dep_delay": 22,
      "arr_delay": 52,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 16,
      "carrier_min": 6,
      "weather_min": 0,
      "nas_min": 30,
      "security_min": 0,
      "bts": "disagrees"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:WN:4321:ORF",
      "tail": "N7732A",
      "origin": "ORF",
      "dest": "BWI",
      "sched_dep_utc": "2026-09-21T17:05:00",
      "sched_arr_utc": "2026-09-21T18:10:00",
      "dep_delay": 33,
      "arr_delay": 14,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 14,
      "absorbed_min": 0
     },
     {
      "hops": 2,
      "leg_id": "2026-09-21:WN:1322:BWI",
      "tail": "N7732A",
      "origin": "BWI",
      "dest": "ORF",
      "sched_dep_utc": "2026-09-21T15:30:00",
      "sched_arr_utc": "2026-09-21T16:30:00",
      "dep_delay": 31,
      "arr_delay": 23,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 8,
      "carrier_min": 15,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 23,
      "absorbed_min": 0
     },
     {
      "hops": 3,
      "leg_id": "2026-09-21:WN:1322:ATL",
      "tail": "N7732A",
      "origin": "ATL",
      "dest": "BWI",
      "sched_dep_utc": "2026-09-21T13:05:00",
      "sched_arr_utc": "2026-09-21T14:55:00",
      "dep_delay": 24,
      "arr_delay": 9,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 9,
      "absorbed_min": 0
     },
     {
      "hops": 4,
      "leg_id": "2026-09-21:WN:2593:BWI",
      "tail": "N7732A",
      "origin": "BWI",
      "dest": "ATL",
      "sched_dep_utc": "2026-09-21T10:35:00",
      "sched_arr_utc": "2026-09-21T12:30:00",
      "dep_delay": 20,
      "arr_delay": 26,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 6,
      "security_min": 20,
      "bts": "none",
      "passed_min": 26,
      "absorbed_min": 0
     },
     {
      "hops": 5,
      "leg_id": "2026-09-20:WN:3328:PVD",
      "tail": "N7732A",
      "origin": "PVD",
      "dest": "BWI",
      "sched_dep_utc": "2026-09-20T20:25:00",
      "sched_arr_utc": "2026-09-20T21:55:00",
      "dep_delay": 2,
      "arr_delay": 0,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 6,
      "leg_id": "2026-09-20:WN:816:BWI",
      "tail": "N7732A",
      "origin": "BWI",
      "dest": "PVD",
      "sched_dep_utc": "2026-09-20T18:30:00",
      "sched_arr_utc": "2026-09-20T19:50:00",
      "dep_delay": 1,
      "arr_delay": -10,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:WN:786:BWI --json"
   }
  }
 ],
 "still_open": 7,
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:WN:786:BWI", "verdict": "not_controllable", "confidence": 0.55, "rationale": "WN786 BWI-BNA arrived +52, and BTS splits it as NAS 30, late aircraft 16, carrier 6. The largest share (30 min) is NAS on this leg itself. The 16 late-aircraft minutes trace to WN4321 ORF-BWI (arr +14, under the 15-min threshold), so the walk stops there. Earlier on the tail, WN1322 BWI-ORF carried carrier 15 min, so at most about 22 of 52 min (6 + 16) could be the airline's. I judge the delay mostly NAS, but with low confidence because the mix is mixed and the late-aircraft part is unresolved.", "legs": [{"leg_id": "2026-09-21:WN:786:BWI", "role": "root"}, {"leg_id": "2026-09-21:WN:4321:ORF", "role": "chain"}, {"leg_id": "2026-09-21:WN:1322:BWI", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:WN:786:BWI",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:WN:786:BWI@agent-b#1",
 "seq": 1,
 "commit": 20,
 "at": "2026-12-11T17:15:26Z",
 "verdict": "not_controllable",
 "confidence": 0.55,
 "rationale": "WN786 BWI-BNA arrived +52, and BTS splits it as NAS 30, late aircraft 16, carrier 6. The largest share (30 min) is NAS on this leg itself. The 16 late-aircraft minutes trace to WN4321 ORF-BWI (arr +14, under the 15-min threshold), so the walk stops there. Earlier on the tail, WN1322 BWI-ORF carried carrier 15 min, so at most about 22 of 52 min (6 + 16) could be the airline's. I judge the delay mostly NAS, but with low confidence because the mix is mixed and the late-aircraft part is unresolved.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1861,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:MQ:3727:DFW",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:25:27Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:MQ:3727:DFW",
    "tailchain": {
     "verdict": "untraceable",
     "cause": null,
     "confidence": "low",
     "rules_agree": true,
     "end": "inbound_uncoded",
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     }
    },
    "summary": "MQ3727 DFW→HRL arrived +32 min late; BTS codes 18 min of it late aircraft, but the inbound MQ3586 ABQ→DFW arrived +5 min (under 15 late), so the trace ends there and this data cannot say whether the airline caused it (BTS also codes 10 min NAS delay on this flight itself).",
    "chain": [
     {
      "leg_id": "2026-09-21:MQ:3727:DFW",
      "role": "asked",
      "arr_delay": 32,
      "bts": "disagrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:MQ:3727:DFW",
      "tail": "N342KR",
      "origin": "DFW",
      "dest": "HRL",
      "sched_dep_utc": "2026-09-21T20:32:00",
      "sched_arr_utc": "2026-09-21T21:58:00",
      "dep_delay": 22,
      "arr_delay": 32,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 18,
      "carrier_min": 4,
      "weather_min": 0,
      "nas_min": 10,
      "security_min": 0,
      "bts": "disagrees"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:MQ:3586:ABQ",
      "tail": "N342KR",
      "origin": "ABQ",
      "dest": "DFW",
      "sched_dep_utc": "2026-09-21T18:13:00",
      "sched_arr_utc": "2026-09-21T20:05:00",
      "dep_delay": 4,
      "arr_delay": 5,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 5,
      "absorbed_min": 0
     },
     {
      "hops": 2,
      "leg_id": "2026-09-21:MQ:3586:DFW",
      "tail": "N342KR",
      "origin": "DFW",
      "dest": "ABQ",
      "sched_dep_utc": "2026-09-21T15:45:00",
      "sched_arr_utc": "2026-09-21T17:38:00",
      "dep_delay": -1,
      "arr_delay": 5,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 5,
      "absorbed_min": 0
     },
     {
      "hops": 3,
      "leg_id": "2026-09-21:MQ:3624:SGF",
      "tail": "N342KR",
      "origin": "SGF",
      "dest": "DFW",
      "sched_dep_utc": "2026-09-21T13:28:00",
      "sched_arr_utc": "2026-09-21T15:00:00",
      "dep_delay": -4,
      "arr_delay": -2,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 4,
      "leg_id": "2026-09-20:MQ:3665:DFW",
      "tail": "N342KR",
      "origin": "DFW",
      "dest": "SGF",
      "sched_dep_utc": "2026-09-21T03:30:00",
      "sched_arr_utc": "2026-09-21T04:58:00",
      "dep_delay": 154,
      "arr_delay": 141,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 22,
      "carrier_min": 119,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 141
     },
     {
      "hops": 5,
      "leg_id": "2026-09-20:MQ:3532:RAP",
      "tail": "N342KR",
      "origin": "RAP",
      "dest": "DFW",
      "sched_dep_utc": "2026-09-20T22:56:00",
      "sched_arr_utc": "2026-09-21T01:24:00",
      "dep_delay": 90,
      "arr_delay": 110,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 89,
      "carrier_min": 1,
      "weather_min": 0,
      "nas_min": 20,
      "security_min": 0,
      "bts": "none",
      "passed_min": 24,
      "absorbed_min": 86
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:MQ:3727:DFW --json"
   }
  }
 ],
 "still_open": 6,
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:MQ:3727:DFW", "verdict": "untraceable", "confidence": 0.5, "rationale": "MQ3727 DFW-HRL arrived +32: BTS codes late aircraft 18, NAS 10, carrier 4. The inbound MQ3586 ABQ-DFW arrived only +5 with a 27-min scheduled turn, so it cannot explain a 22-min departure delay. Further back, MQ3665 DFW-SGF (carrier 119) was fully absorbed (absorbed_min 141). The data does not support BTS's 18 late-aircraft minutes. The traceable part is NAS 10 vs carrier 4, which is too small a share of 32 min to call either way.", "legs": [{"leg_id": "2026-09-21:MQ:3727:DFW", "role": "context"}, {"leg_id": "2026-09-21:MQ:3586:ABQ", "role": "chain"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:MQ:3727:DFW",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:MQ:3727:DFW@agent-b#1",
 "seq": 1,
 "commit": 26,
 "at": "2026-12-11T17:15:37Z",
 "verdict": "untraceable",
 "confidence": 0.5,
 "rationale": "MQ3727 DFW-HRL arrived +32: BTS codes late aircraft 18, NAS 10, carrier 4. The inbound MQ3586 ABQ-DFW arrived only +5 with a 27-min scheduled turn, so it cannot explain a 22-min departure delay. Further back, MQ3665 DFW-SGF (carrier 119) was fully absorbed (absorbed_min 141). The data does not support BTS's 18 late-aircraft minutes. The traceable part is NAS 10 vs carrier 4, which is too small a share of 32 min to call either way.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1682,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:UA:1150:DFW",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:25:39Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:UA:1150:DFW",
    "tailchain": {
     "verdict": "untraceable",
     "cause": "unknown",
     "confidence": "low",
     "rules_agree": true,
     "end": null,
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": "2026-09-21:UA:2290:ORD",
      "cause": "unknown",
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": "2026-09-21:UA:2290:ORD",
      "cause": "unknown",
      "verdict": "untraceable"
     }
    },
    "summary": "UA1150 DFW→ORD arrived +46 min late; it started 1 flight back (6 h 8 min earlier, scheduled) on UA2290 ORD→DFW: a delay of 34 min, but BTS codes that leg late-aircraft as well (or gives no cause), so the trace stops short of the real start and this data cannot say whether the airline caused it.",
    "chain": [
     {
      "leg_id": "2026-09-21:UA:2290:ORD",
      "role": "root",
      "arr_delay": 47,
      "bts": "disagrees",
      "passed_min": 38,
      "added": null
     },
     {
      "leg_id": "2026-09-21:UA:1150:DFW",
      "role": "asked",
      "arr_delay": 46,
      "bts": "agrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:UA:1150:DFW",
      "tail": "N25201",
      "origin": "DFW",
      "dest": "ORD",
      "sched_dep_utc": "2026-09-21T21:12:00",
      "sched_arr_utc": "2026-09-21T23:48:00",
      "dep_delay": 41,
      "arr_delay": 46,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 36,
      "carrier_min": 5,
      "weather_min": 0,
      "nas_min": 5,
      "security_min": 0,
      "bts": "agrees"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:UA:2290:ORD",
      "tail": "N25201",
      "origin": "ORD",
      "dest": "DFW",
      "sched_dep_utc": "2026-09-21T17:40:00",
      "sched_arr_utc": "2026-09-21T20:10:00",
      "dep_delay": 40,
      "arr_delay": 47,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 34,
      "carrier_min": 6,
      "weather_min": 0,
      "nas_min": 7,
      "security_min": 0,
      "bts": "disagrees",
      "passed_min": 38,
      "absorbed_min": 9
     },
     {
      "hops": 2,
      "leg_id": "2026-09-21:UA:1314:SJC",
      "tail": "N25201",
      "origin": "SJC",
      "dest": "ORD",
      "sched_dep_utc": "2026-09-21T13:30:00",
      "sched_arr_utc": "2026-09-21T17:55:00",
      "dep_delay": 1,
      "arr_delay": -32,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 3,
      "leg_id": "2026-09-20:UA:481:ORD",
      "tail": "N25201",
      "origin": "ORD",
      "dest": "SJC",
      "sched_dep_utc": "2026-09-21T01:03:00",
      "sched_arr_utc": "2026-09-21T05:50:00",
      "dep_delay": -2,
      "arr_delay": -6,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 4,
      "leg_id": "2026-09-20:UA:2059:ROC",
      "tail": "N25201",
      "origin": "ROC",
      "dest": "ORD",
      "sched_dep_utc": "2026-09-20T21:52:00",
      "sched_arr_utc": "2026-09-21T00:00:00",
      "dep_delay": 3,
      "arr_delay": 0,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 5,
      "leg_id": "2026-09-20:UA:1239:ORD",
      "tail": "N25201",
      "origin": "ORD",
      "dest": "ROC",
      "sched_dep_utc": "2026-09-20T18:55:00",
      "sched_arr_utc": "2026-09-20T20:44:00",
      "dep_delay": -1,
      "arr_delay": 0,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 6,
      "leg_id": "2026-09-20:UA:1310:LGA",
      "tail": "N25201",
      "origin": "LGA",
      "dest": "ORD",
      "sched_dep_utc": "2026-09-20T14:15:00",
      "sched_arr_utc": "2026-09-20T16:59:00",
      "dep_delay": -5,
      "arr_delay": 50,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 50,
      "security_min": 0,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 50
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:UA:1150:DFW --json"
   }
  }
 ],
 "still_open": 4,
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Answer:**

Status: I've judged 4 of up to 8 Decisions and am recording the fifth now, UA1150.

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:UA:1150:DFW", "verdict": "untraceable", "confidence": 0.6, "rationale": "UA1150 DFW-ORD arrived +46, and BTS codes late aircraft 36, carrier 5, NAS 5. The inbound UA2290 ORD-DFW arrived +47 with late aircraft 34, carrier 6, NAS 7. UA2290's own cause is only 13 min. Its inbound UA1314 SJC-ORD arrived 32 min early (arr_delay -32), so nothing upstream supports the 34 late-aircraft minutes. Earlier delay (UA1310 LGA-ORD, NAS 50) was fully absorbed. The delay's origin is not recoverable from this data, and the traceable minutes are split between carrier and NAS.", "legs": [{"leg_id": "2026-09-21:UA:2290:ORD", "role": "chain"}, {"leg_id": "2026-09-21:UA:1150:DFW", "role": "context"}, {"leg_id": "2026-09-21:UA:1314:SJC", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:UA:1150:DFW",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:UA:1150:DFW@agent-b#1",
 "seq": 1,
 "commit": 32,
 "at": "2026-12-11T17:15:48Z",
 "verdict": "untraceable",
 "confidence": 0.6,
 "rationale": "UA1150 DFW-ORD arrived +46, and BTS codes late aircraft 36, carrier 5, NAS 5. The inbound UA2290 ORD-DFW arrived +47 with late aircraft 34, carrier 6, NAS 7. UA2290's own cause is only 13 min. Its inbound UA1314 SJC-ORD arrived 32 min early (arr_delay -32), so nothing upstream supports the 34 late-aircraft minutes. Earlier delay (UA1310 LGA-ORD, NAS 50) was fully absorbed. The delay's origin is not recoverable from this data, and the traceable minutes are split between carrier and NAS.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1065,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:WN:2158:LAS",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:25:50Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:WN:2158:LAS",
    "tailchain": {
     "verdict": "untraceable",
     "cause": null,
     "confidence": "low",
     "rules_agree": true,
     "end": "inbound_uncoded",
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     }
    },
    "summary": "WN2158 LAS→DEN arrived +23 min late; BTS codes 16 min of it late aircraft, but the inbound WN1241 DEN→LAS arrived -10 min (under 15 late), so the trace ends there and this data cannot say whether the airline caused it (BTS also codes 7 min NAS delay on this flight itself).",
    "chain": [
     {
      "leg_id": "2026-09-21:WN:2158:LAS",
      "role": "asked",
      "arr_delay": 23,
      "bts": "disagrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:WN:2158:LAS",
      "tail": "N284WN",
      "origin": "LAS",
      "dest": "DEN",
      "sched_dep_utc": "2026-09-21T21:20:00",
      "sched_arr_utc": "2026-09-21T23:15:00",
      "dep_delay": 16,
      "arr_delay": 23,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 16,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 7,
      "security_min": 0,
      "bts": "disagrees"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:WN:1241:DEN",
      "tail": "N284WN",
      "origin": "DEN",
      "dest": "LAS",
      "sched_dep_utc": "2026-09-21T18:40:00",
      "sched_arr_utc": "2026-09-21T20:35:00",
      "dep_delay": -1,
      "arr_delay": -10,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 2,
      "leg_id": "2026-09-21:WN:2494:MCI",
      "tail": "N284WN",
      "origin": "MCI",
      "dest": "DEN",
      "sched_dep_utc": "2026-09-21T15:45:00",
      "sched_arr_utc": "2026-09-21T17:30:00",
      "dep_delay": 17,
      "arr_delay": 12,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 12
     },
     {
      "hops": 3,
      "leg_id": "2026-09-21:WN:978:HOU",
      "tail": "N284WN",
      "origin": "HOU",
      "dest": "MCI",
      "sched_dep_utc": "2026-09-21T13:05:00",
      "sched_arr_utc": "2026-09-21T15:05:00",
      "dep_delay": -3,
      "arr_delay": 0,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 4,
      "leg_id": "2026-09-21:WN:2314:JAN",
      "tail": "N284WN",
      "origin": "JAN",
      "dest": "HOU",
      "sched_dep_utc": "2026-09-21T10:55:00",
      "sched_arr_utc": "2026-09-21T12:20:00",
      "dep_delay": -3,
      "arr_delay": -6,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 5,
      "leg_id": "2026-09-20:WN:4417:HOU",
      "tail": "N284WN",
      "origin": "HOU",
      "dest": "JAN",
      "sched_dep_utc": "2026-09-20T23:50:00",
      "sched_arr_utc": "2026-09-21T01:20:00",
      "dep_delay": 21,
      "arr_delay": -2,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 6,
      "leg_id": "2026-09-20:WN:2311:ELP",
      "tail": "N284WN",
      "origin": "ELP",
      "dest": "HOU",
      "sched_dep_utc": "2026-09-20T21:05:00",
      "sched_arr_utc": "2026-09-20T22:55:00",
      "dep_delay": 43,
      "arr_delay": 39,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 39,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 34,
      "absorbed_min": 5
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:WN:2158:LAS --json"
   }
  }
 ],
 "still_open": 3,
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:WN:2158:LAS", "verdict": "not_controllable", "confidence": 0.5, "rationale": "WN2158 LAS-DEN arrived +23, and BTS codes late aircraft 16, NAS 7, carrier 0. The inbound WN1241 DEN-LAS arrived 10 min early (arr_delay -10), and earlier legs were on time or absorbed (WN2494 MCI-DEN +12), so the 16 late-aircraft minutes have no supporting upstream delay. The only cause that BTS names for a specific delay is NAS 7, and no carrier minutes appear anywhere on the path. I lean not controllable, but with low confidence since 16 of 23 min are unexplained.", "legs": [{"leg_id": "2026-09-21:WN:2158:LAS", "role": "root"}, {"leg_id": "2026-09-21:WN:1241:DEN", "role": "chain"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:WN:2158:LAS",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:WN:2158:LAS@agent-b#1",
 "seq": 1,
 "commit": 38,
 "at": "2026-12-11T17:15:59Z",
 "verdict": "not_controllable",
 "confidence": 0.5,
 "rationale": "WN2158 LAS-DEN arrived +23, and BTS codes late aircraft 16, NAS 7, carrier 0. The inbound WN1241 DEN-LAS arrived 10 min early (arr_delay -10), and earlier legs were on time or absorbed (WN2494 MCI-DEN +12), so the 16 late-aircraft minutes have no supporting upstream delay. The only cause that BTS names for a specific delay is NAS 7, and no carrier minutes appear anywhere on the path. I lean not controllable, but with low confidence since 16 of 23 min are unexplained.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 2713,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:2976:ORD",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:26:01Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:AA:2976:ORD",
    "tailchain": {
     "verdict": "untraceable",
     "cause": "unknown",
     "confidence": "low",
     "rules_agree": true,
     "end": null,
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": "2026-09-21:AA:2131:ORD",
      "cause": "unknown",
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": "2026-09-21:AA:2131:ORD",
      "cause": "unknown",
      "verdict": "untraceable"
     }
    },
    "summary": "AA2976 ORD→CLT arrived +615 min late; it started 2 flights back (13 h 12 min earlier, scheduled) on AA2131 ORD→SAN: a delay of 110 min, but BTS codes that leg late-aircraft as well (or gives no cause), so the trace stops short of the real start and this data cannot say whether the airline caused it.",
    "chain": [
     {
      "leg_id": "2026-09-21:AA:2131:ORD",
      "role": "root",
      "arr_delay": 118,
      "bts": "disagrees",
      "passed_min": 115,
      "added": null
     },
     {
      "leg_id": "2026-09-21:AA:2131:SAN",
      "role": "inherited",
      "arr_delay": 113,
      "bts": "agrees",
      "passed_min": 110,
      "added": null
     },
     {
      "leg_id": "2026-09-21:AA:2976:ORD",
      "role": "asked",
      "arr_delay": 615,
      "bts": "agrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:AA:2976:ORD",
      "tail": "N931AM",
      "origin": "ORD",
      "dest": "CLT",
      "sched_dep_utc": "2026-09-22T02:01:00",
      "sched_arr_utc": "2026-09-22T04:04:00",
      "dep_delay": 624,
      "arr_delay": 615,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 104,
      "carrier_min": 511,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "agrees"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:AA:2131:SAN",
      "tail": "N931AM",
      "origin": "SAN",
      "dest": "ORD",
      "sched_dep_utc": "2026-09-21T20:10:00",
      "sched_arr_utc": "2026-09-22T00:59:00",
      "dep_delay": 121,
      "arr_delay": 113,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 106,
      "carrier_min": 7,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "agrees",
      "passed_min": 110,
      "absorbed_min": 3
     },
     {
      "hops": 2,
      "leg_id": "2026-09-21:AA:2131:ORD",
      "tail": "N931AM",
      "origin": "ORD",
      "dest": "SAN",
      "sched_dep_utc": "2026-09-21T14:52:00",
      "sched_arr_utc": "2026-09-21T19:15:00",
      "dep_delay": 111,
      "arr_delay": 118,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 110,
      "carrier_min": 1,
      "weather_min": 0,
      "nas_min": 7,
      "security_min": 0,
      "bts": "disagrees",
      "passed_min": 115,
      "absorbed_min": 3
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:AA:2976:ORD --json"
   }
  }
 ],
 "still_open": 1,
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:2976:ORD", "verdict": "controllable", "confidence": 0.9, "rationale": "AA2976 ORD-CLT arrived +615, and BTS codes 511 min as carrier on this leg itself (carrier_min 511, late aircraft 104, NAS and weather 0). That is about 83% of the delay, and it is the airline's own. The remaining 104 late-aircraft minutes come from AA2131 SAN-ORD (+113, carrier 7, late aircraft 106) and AA2131 ORD-SAN (+118, late aircraft 110, NAS 7). Those upstream legs have no clear cause, so TailChain's untraceable is too cautious. Carrier minutes alone decide it.", "legs": [{"leg_id": "2026-09-21:AA:2976:ORD", "role": "root"}, {"leg_id": "2026-09-21:AA:2131:SAN", "role": "chain"}, {"leg_id": "2026-09-21:AA:2131:ORD", "role": "chain"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:2976:ORD",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:AA:2976:ORD@agent-b#1",
 "seq": 1,
 "commit": 44,
 "at": "2026-12-11T17:16:10Z",
 "verdict": "controllable",
 "confidence": 0.9,
 "rationale": "AA2976 ORD-CLT arrived +615, and BTS codes 511 min as carrier on this leg itself (carrier_min 511, late aircraft 104, NAS and weather 0). That is about 83% of the delay, and it is the airline's own. The remaining 104 late-aircraft minutes come from AA2131 SAN-ORD (+113, carrier 7, late aircraft 106) and AA2131 ORD-SAN (+118, late aircraft 110, NAS 7). Those upstream legs have no clear cause, so TailChain's untraceable is too cautious. Carrier minutes alone decide it.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 2810,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:F9:3283:DFW",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:26:12Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:F9:3283:DFW",
    "tailchain": {
     "verdict": "untraceable",
     "cause": null,
     "confidence": "low",
     "rules_agree": true,
     "end": "no_link",
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": null,
      "cause": null,
      "verdict": "untraceable"
     }
    },
    "summary": "F93283 DFW→PHX arrived +1060 min late; BTS codes 1057 min of it late aircraft, but this aircraft's previous leg in the data, F91267 SLC→LAX (2026-09-21:F9:1267:SLC), does not connect to DFW (an aircraft swap or a conflicting tail record), so the trace ends there and this data cannot say whether the airline caused it (BTS also codes 3 min NAS delay on this flight itself).",
    "chain": [
     {
      "leg_id": "2026-09-21:F9:3283:DFW",
      "role": "asked",
      "arr_delay": 1060,
      "bts": "disagrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:F9:3283:DFW",
      "tail": "N391FR",
      "origin": "DFW",
      "dest": "PHX",
      "sched_dep_utc": "2026-09-22T02:04:00",
      "sched_arr_utc": "2026-09-22T04:50:00",
      "dep_delay": 1057,
      "arr_delay": 1060,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 1057,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 3,
      "security_min": 0,
      "bts": "disagrees"
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:F9:3283:DFW --json"
   }
  }
 ],
 "still_open": 0,
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:F9:3283:DFW", "verdict": "untraceable", "confidence": 0.8, "rationale": "F93283 DFW-PHX left 1057 min late and arrived +1060, with BTS coding 1057 min as late aircraft and only 3 min NAS (carrier 0). The only prior leg on N391FR, F91267 SLC-LAX, does not connect to DFW, so the tail record is broken and the trace ends (no_link). A delay of about 17.6 h clearly came from an earlier aircraft problem, but the data can't show what it was or who caused it.", "legs": [{"leg_id": "2026-09-21:F9:3283:DFW", "role": "context"}, {"leg_id": "2026-09-21:F9:1267:SLC", "role": "context"}]}`

**Tool call:** `ledger_summary` `{}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:F9:3283:DFW",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:F9:3283:DFW@agent-b#1",
 "seq": 1,
 "commit": 48,
 "at": "2026-12-11T17:16:19Z",
 "verdict": "untraceable",
 "confidence": 0.8,
 "rationale": "F93283 DFW-PHX left 1057 min late and arrived +1060, with BTS coding 1057 min as late aircraft and only 3 min NAS (carrier 0). The only prior leg on N391FR, F91267 SLC-LAX, does not connect to DFW, so the tail record is broken and the trace ends (no_link). A delay of about 17.6 h clearly came from an earlier aircraft problem, but the data can't show what it was or who caused it.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1856,
 "ledger": "stores/ledger",
 "evidence": {
  "cypher": [
   "queries/ledger_record.cypher"
  ],
  "transaction": "lease check, leg check and write in one transaction, committed before this answer"
 },
 "store": "bundles/demo.rl"
}
```
</details>

<details><summary>Result of <code>ledger_summary</code></summary>

```json
{
 "commits": 48,
 "quorum": 2,
 "docket": 12,
 "source": "bundles/demo.rl",
 "judgments": {
  "total": 24,
  "current": 24,
  "superseded": 0,
  "decisions_judged": 12
 },
 "verdicts": {
  "untraceable": 11,
  "controllable": 4,
  "not_controllable": 9
 },
 "between_agents": {
  "decisions_with_2_or_more": 12,
  "unanimous": 11,
  "n": 12,
  "agree": 11,
  "rate": 0.917,
  "counted_as": "pairs of current Judgments by different agents on the same Decision"
 },
 "with_tailchain": {
  "n": 24,
  "agree": 17,
  "rate": 0.708
 },
 "with_rules": {
  "soft_slack_aware": {
   "n": 24,
   "agree": 17,
   "rate": 0.708
  },
  "hard_bts_codes_v1": {
   "n": 24,
   "agree": 15,
   "rate": 0.625
  },
  "where_rule_verdicts_differ": {
   "judgments": 2,
   "soft": 2,
   "hard": 0,
   "neither": 0
  },
  "root_leg": {
   "judgments_naming_a_root": 13,
   "soft": 5,
   "hard": 1
  }
 },
 "by_tailchain_cause": {
  "NAS": {
   "n": 4,
   "agree_with_tailchain": 4
  },
  "carrier": {
   "n": 2,
   "agree_with_tailchain": 2
  },
  "none (untraced)": {
   "n": 12,
   "agree_with_tailchain": 9
  },
  "unknown": {
   "n": 6,
   "agree_with_tailchain": 2
  }
 },
 "by_confidence": [
  {
   "confidence": "0.00-0.50",
   "n": 0,
   "agree_with_tailchain": 0
  },
  {
   "confidence": "0.50-0.70",
   "n": 8,
   "agree_with_tailchain": 3
  },
  {
   "confidence": "0.70-0.85",
   "n": 9,
   "agree_with_tailchain": 9
  },
  {
   "confidence": "0.85-1.00",
   "n": 7,
   "agree_with_tailchain": 5
  }
 ],
 "agents": {
  "agent-a": {
   "model": "claude sonnet (Claude Code -p)",
   "current": 9,
   "superseded": 0,
   "verdicts": {
    "untraceable": 4,
    "controllable": 2,
    "not_controllable": 3
   },
   "mean_confidence": 0.739,
   "agree_with_tailchain": 7
  },
  "agent-b": {
   "model": "claude sonnet (Claude Code -p)",
   "current": 8,
   "superseded": 0,
   "verdicts": {
    "untraceable": 4,
    "controllable": 1,
    "not_controllable": 3
   },
   "mean_confidence": 0.688,
   "agree_with_tailchain": 5
  },
  "agent-c": {
   "model": "claude sonnet (Claude Code -p)",
   "current": 7,
   "superseded": 0,
   "verdicts": {
    "controllable": 1,
    "not_controllable": 3,
    "untraceable": 3
   },
   "mean_confidence": 0.729,
   "agree_with_tailchain": 5
  }
 },
 "claims": {
  "total": 24,
  "released": 24,
  "live": 0,
  "expired": 0,
  "taken": 24
 },
 "store": "bundles/demo.rl"
}
```
</details>

**Answer:**

I judged 8 Decisions, and the queue was empty after that. I agreed with TailChain on 5 of the 8 (the ledger counts agent-b at 5 of 8).

I was least sure of WN786 BWI→BNA, where I chose not_controllable at 0.55. BTS splits its +52 min as NAS 30, late aircraft 16 and carrier 6, and the walk stops at an inbound that was only +14. WN2158 LAS→DEN and MQ3727 DFW→HRL were close behind, at 0.5 each.

_Real run of Claude Code (`claude -p`, model sonnet) against `tailchain mcp --store bundles/demo.rl --ledger stores/ledger`, unedited: 18 turns, $0.17._
