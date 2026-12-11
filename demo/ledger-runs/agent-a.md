# Judgment Ledger run: agent-a

**Question:** You are agent-a, one of three agents adjudicating, in a shared Judgment Ledger, the flight delays TailChain could not settle on its own. TailChain traces a late flight back along its aircraft to the leg where the delay started, by two rules: the soft slack-aware rule (TailChain's verdict; a scheduled turn can absorb an inbound delay) and the hard bts-codes-v1 rule (follows BTS's late-aircraft codes back). These Decisions are flagged needs_judgment: the rules disagree, or the walk stops before a cause.

Repeat up to 8 times: call open_judgments (limit 1); if claimed is empty, stop. For the claimed Decision, read its evidence (both rules' roots and verdicts, the path with BTS's own delay minutes per leg, where an untraced walk stops); call why_late or precedents only if you need more. Decide: controllable (the airline's own delay: carrier, or cancel code A), not_controllable (NAS, weather or security) or untraceable (this data cannot tell). Then call record_judgment with decision_id, verdict, confidence (0 to 1; lower it when the evidence is thin), a rationale of 2 to 4 sentences quoting BTS minutes and leg ids, and legs: the leg you hold the delay started on (role root), legs it passed through (role chain), others you relied on (role context). You may disagree with TailChain and with either rule; say why.

Finally call ledger_summary and end with three lines: how many you judged, how often you agreed with TailChain, and the case you were least sure of.

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:DL:607:JFK",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:17:05Z"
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
 "lock_wait_ms": 3167,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:DL:607:JFK", "verdict": "not_controllable", "confidence": 0.85, "rationale": "DL607 left JFK 3 min early (dep_delay -3) and BTS codes its own 19 min arrival delay as NAS (nas_min 19, late_aircraft_min 0). The inbound DL795 LAS-JFK was +47 but arrived 00:40Z and DL607 was scheduled 11:30Z, so the overnight turn absorbed all 47 min (passed_min 0). The hard rule's root DL334 DTW (carrier 81 min) is two hops back and fully absorbed, so it did not cause this delay; I side with the soft rule.", "legs": [{"leg_id": "2026-09-21:DL:607:JFK", "role": "root"}, {"leg_id": "2026-09-20:DL:795:LAS", "role": "chain"}, {"leg_id": "2026-09-20:DL:334:DTW", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:DL:607:JFK",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:DL:607:JFK@agent-a#1",
 "seq": 1,
 "commit": 6,
 "at": "2026-12-11T17:07:14Z",
 "verdict": "not_controllable",
 "confidence": 0.85,
 "rationale": "DL607 left JFK 3 min early (dep_delay -3) and BTS codes its own 19 min arrival delay as NAS (nas_min 19, late_aircraft_min 0). The inbound DL795 LAS-JFK was +47 but arrived 00:40Z and DL607 was scheduled 11:30Z, so the overnight turn absorbed all 47 min (passed_min 0). The hard rule's root DL334 DTW (carrier 81 min) is two hops back and fully absorbed, so it did not cause this delay; I side with the soft rule.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 4031,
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
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:2355:DCA",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:17:25Z"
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
 "lock_wait_ms": 9581,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:2355:DCA", "verdict": "untraceable", "confidence": 0.8, "rationale": "AA2355 DCA-DJT left 510 min late and BTS codes all 500 arrival minutes as late aircraft (carrier_min 0, nas_min 0). The prior leg on tail N827AW in the data, AA2953 MEM-DCA, does not connect to DCA, so the trace stops at no_link (aircraft swap or conflicting tail record). Without an upstream leg there is no root cause to quote, and a late-aircraft code alone does not say whether the airline or the NAS caused the original delay.", "legs": [{"leg_id": "2026-09-21:AA:2355:DCA", "role": "context"}, {"leg_id": "2026-09-21:AA:2953:MEM", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:2355:DCA",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:AA:2355:DCA@agent-a#1",
 "seq": 1,
 "commit": 16,
 "at": "2026-12-11T17:07:38Z",
 "verdict": "untraceable",
 "confidence": 0.8,
 "rationale": "AA2355 DCA-DJT left 510 min late and BTS codes all 500 arrival minutes as late aircraft (carrier_min 0, nas_min 0). The prior leg on tail N827AW in the data, AA2953 MEM-DCA, does not connect to DCA, so the trace stops at no_link (aircraft swap or conflicting tail record). Without an upstream leg there is no root cause to quote, and a late-aircraft code alone does not say whether the airline or the NAS caused the original delay.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 7514,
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
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:WN:786:BWI",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:17:40Z"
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
 "lock_wait_ms": 1179,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:WN:786:BWI", "verdict": "not_controllable", "confidence": 0.5, "rationale": "WN786 BWI-BNA arrived +52, and BTS splits it as nas_min 30, late_aircraft_min 16, carrier_min 6 on the flight itself. The largest block, 30 min, is NAS, so I lean not_controllable even though TailChain's walk ends at inbound_uncoded (inbound WN4321 ORF-BWI arrived +14, under the 15 min threshold). The 16 late-aircraft min trace loosely to WN1322 BWI-ORF (carrier_min 15), so up to about 22 min could be the airline's, which keeps confidence low. The verdict rests on NAS being the biggest share, not on a clean chain.", "legs": [{"leg_id": "2026-09-21:WN:786:BWI", "role": "root"}, {"leg_id": "2026-09-21:WN:4321:ORF", "role": "chain"}, {"leg_id": "2026-09-21:WN:1322:BWI", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:WN:786:BWI",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:WN:786:BWI@agent-a#1",
 "seq": 1,
 "commit": 21,
 "at": "2026-12-11T17:07:50Z",
 "verdict": "not_controllable",
 "confidence": 0.5,
 "rationale": "WN786 BWI-BNA arrived +52, and BTS splits it as nas_min 30, late_aircraft_min 16, carrier_min 6 on the flight itself. The largest block, 30 min, is NAS, so I lean not_controllable even though TailChain's walk ends at inbound_uncoded (inbound WN4321 ORF-BWI arrived +14, under the 15 min threshold). The 16 late-aircraft min trace loosely to WN1322 BWI-ORF (carrier_min 15), so up to about 22 min could be the airline's, which keeps confidence low. The verdict rests on NAS being the biggest share, not on a clean chain.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 3412,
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
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:MQ:3727:DFW",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:17:53Z"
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
 "lock_wait_ms": 1600,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:MQ:3727:DFW", "verdict": "untraceable", "confidence": 0.6, "rationale": "MQ3727 DFW-HRL arrived +32; BTS codes late_aircraft_min 18, nas_min 10, carrier_min 4. The inbound MQ3586 ABQ-DFW arrived only +5 (about 27 min of slack before the 20:32Z departure), so it cannot explain the 18 late-aircraft min, and the earlier delays (MQ3665 DFW-SGF +141, carrier 119) were fully absorbed (absorbed_min 141). The majority of the delay has a code that the tail data contradicts, so the data cannot say who caused it. Only the 10 min NAS and 4 min carrier are attributable, and they are the minority.", "legs": [{"leg_id": "2026-09-21:MQ:3727:DFW", "role": "context"}, {"leg_id": "2026-09-21:MQ:3586:ABQ", "role": "chain"}, {"leg_id": "2026-09-20:MQ:3665:DFW", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:MQ:3727:DFW",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:MQ:3727:DFW@agent-a#1",
 "seq": 1,
 "commit": 26,
 "at": "2026-12-11T17:08:04Z",
 "verdict": "untraceable",
 "confidence": 0.6,
 "rationale": "MQ3727 DFW-HRL arrived +32; BTS codes late_aircraft_min 18, nas_min 10, carrier_min 4. The inbound MQ3586 ABQ-DFW arrived only +5 (about 27 min of slack before the 20:32Z departure), so it cannot explain the 18 late-aircraft min, and the earlier delays (MQ3665 DFW-SGF +141, carrier 119) were fully absorbed (absorbed_min 141). The majority of the delay has a code that the tail data contradicts, so the data cannot say who caused it. Only the 10 min NAS and 4 min carrier are attributable, and they are the minority.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 3678,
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
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:UA:1150:DFW",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:18:07Z"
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
 "lock_wait_ms": 1479,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Answer:**

I'm on the fifth decision, UA1150 DFW→ORD. The evidence is read, and I'm recording my judgment now.

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:UA:1150:DFW", "verdict": "untraceable", "confidence": 0.65, "rationale": "UA1150 DFW-ORD arrived +46 with late_aircraft_min 36 (carrier 5, NAS 5), and the delay passes (passed_min 38) from UA2290 ORD-DFW, which left +40 and arrived +47. UA2290's own codes are late_aircraft 34, carrier 6, NAS 7, yet its inbound UA1314 SJC-ORD arrived 32 min early, so the 34 late-aircraft min have no upstream source. The chain ends in a late-aircraft code that the tail data contradicts, and the attributable minutes (carrier 6, NAS 7) are small and split. The earlier NAS 50 on UA1310 LGA-ORD was fully absorbed, so it is not the cause. I agree with TailChain that this is untraceable.", "legs": [{"leg_id": "2026-09-21:UA:2290:ORD", "role": "root"}, {"leg_id": "2026-09-21:UA:1150:DFW", "role": "chain"}, {"leg_id": "2026-09-21:UA:1314:SJC", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:UA:1150:DFW",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:UA:1150:DFW@agent-a#1",
 "seq": 1,
 "commit": 31,
 "at": "2026-12-11T17:08:19Z",
 "verdict": "untraceable",
 "confidence": 0.65,
 "rationale": "UA1150 DFW-ORD arrived +46 with late_aircraft_min 36 (carrier 5, NAS 5), and the delay passes (passed_min 38) from UA2290 ORD-DFW, which left +40 and arrived +47. UA2290's own codes are late_aircraft 34, carrier 6, NAS 7, yet its inbound UA1314 SJC-ORD arrived 32 min early, so the 34 late-aircraft min have no upstream source. The chain ends in a late-aircraft code that the tail data contradicts, and the attributable minutes (carrier 6, NAS 7) are small and split. The earlier NAS 50 on UA1310 LGA-ORD was fully absorbed, so it is not the cause. I agree with TailChain that this is untraceable.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 3530,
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
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:527:CLT",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:18:30Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:AA:527:CLT",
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
      "root_leg_id": "2026-09-21:AA:2030:CLT",
      "cause": "unknown",
      "verdict": "untraceable"
     },
     "hard": {
      "root_leg_id": "2026-09-21:AA:2030:CLT",
      "cause": "unknown",
      "verdict": "untraceable"
     }
    },
    "summary": "AA527 CLT→DCA arrived +38 min late; it started 2 flights back (7 h 41 min earlier, scheduled) on AA2030 CLT→MSY: a delay of 18 min, but BTS codes that leg late-aircraft as well (or gives no cause), so the trace stops short of the real start and this data cannot say whether the airline caused it (+28 min added on AA2997 MSY→CLT, BTS: carrier 18, NAS 5).",
    "chain": [
     {
      "leg_id": "2026-09-21:AA:2030:CLT",
      "role": "root",
      "arr_delay": 21,
      "bts": "disagrees",
      "passed_min": 21,
      "added": null
     },
     {
      "leg_id": "2026-09-21:AA:2997:MSY",
      "role": "inherited",
      "arr_delay": 49,
      "bts": "agrees",
      "passed_min": 20,
      "added": {
       "minutes": 28,
       "bts": "carrier 18, NAS 5"
      }
     },
     {
      "leg_id": "2026-09-21:AA:527:CLT",
      "role": "asked",
      "arr_delay": 38,
      "bts": "disagrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:AA:527:CLT",
      "tail": "N104UW",
      "origin": "CLT",
      "dest": "DCA",
      "sched_dep_utc": "2026-09-21T23:04:00",
      "sched_arr_utc": "2026-09-22T00:35:00",
      "dep_delay": 20,
      "arr_delay": 38,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 12,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 26,
      "security_min": 0,
      "bts": "disagrees"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:AA:2997:MSY",
      "tail": "N104UW",
      "origin": "MSY",
      "dest": "CLT",
      "sched_dep_utc": "2026-09-21T19:30:00",
      "sched_arr_utc": "2026-09-21T21:37:00",
      "dep_delay": 44,
      "arr_delay": 49,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 26,
      "carrier_min": 18,
      "weather_min": 0,
      "nas_min": 5,
      "security_min": 0,
      "bts": "agrees",
      "passed_min": 20,
      "absorbed_min": 29
     },
     {
      "hops": 2,
      "leg_id": "2026-09-21:AA:2030:CLT",
      "tail": "N104UW",
      "origin": "CLT",
      "dest": "MSY",
      "sched_dep_utc": "2026-09-21T16:54:00",
      "sched_arr_utc": "2026-09-21T18:50:00",
      "dep_delay": 34,
      "arr_delay": 21,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 18,
      "carrier_min": 3,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "disagrees",
      "passed_min": 21,
      "absorbed_min": 0
     },
     {
      "hops": 3,
      "leg_id": "2026-09-21:AA:3297:SAT",
      "tail": "N104UW",
      "origin": "SAT",
      "dest": "CLT",
      "sched_dep_utc": "2026-09-21T13:55:00",
      "sched_arr_utc": "2026-09-21T16:51:00",
      "dep_delay": -9,
      "arr_delay": -18,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 4,
      "leg_id": "2026-09-20:AA:546:DFW",
      "tail": "N104UW",
      "origin": "DFW",
      "dest": "SAT",
      "sched_dep_utc": "2026-09-21T00:56:00",
      "sched_arr_utc": "2026-09-21T02:06:00",
      "dep_delay": -1,
      "arr_delay": 27,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 27,
      "security_min": 0,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 27
     },
     {
      "hops": 5,
      "leg_id": "2026-09-20:AA:2037:CHA",
      "tail": "N104UW",
      "origin": "CHA",
      "dest": "DFW",
      "sched_dep_utc": "2026-09-20T20:11:00",
      "sched_arr_utc": "2026-09-20T22:33:00",
      "dep_delay": 54,
      "arr_delay": 60,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 9,
      "carrier_min": 45,
      "weather_min": 0,
      "nas_min": 6,
      "security_min": 0,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 60
     },
     {
      "hops": 6,
      "leg_id": "2026-09-20:AA:2037:DFW",
      "tail": "N104UW",
      "origin": "DFW",
      "dest": "CHA",
      "sched_dep_utc": "2026-09-20T17:23:00",
      "sched_arr_utc": "2026-09-20T19:26:00",
      "dep_delay": 16,
      "arr_delay": 9,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 9,
      "absorbed_min": 0
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:AA:527:CLT --json"
   }
  }
 ],
 "still_open": 2,
 "lock_wait_ms": 9388,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:527:CLT", "verdict": "not_controllable", "confidence": 0.7, "rationale": "AA527 CLT-DCA arrived +38, and BTS codes nas_min 26, late_aircraft_min 12 and carrier_min 0 on the flight itself, so NAS is about two thirds of the delay. The 12 late-aircraft min come from AA2997 MSY-CLT (+49; carrier 18, NAS 5, late aircraft 26), which passed only 20 min on. That chain runs back to AA2030 CLT-MSY, whose 18 late-aircraft min are unexplained because its inbound AA3297 SAT-CLT arrived 18 min early. Even if all 12 inherited min were the airline's, NAS stays the larger share, so I call it not_controllable. TailChain's untraceable reflects the unresolved root, but the flight's own coding is enough to decide.", "legs": [{"leg_id": "2026-09-21:AA:527:CLT", "role": "root"}, {"leg_id": "2026-09-21:AA:2997:MSY", "role": "chain"}, {"leg_id": "2026-09-21:AA:2030:CLT", "role": "chain"}, {"leg_id": "2026-09-21:AA:3297:SAT", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:527:CLT",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:AA:527:CLT@agent-a#1",
 "seq": 1,
 "commit": 40,
 "at": "2026-12-11T17:08:42Z",
 "verdict": "not_controllable",
 "confidence": 0.7,
 "rationale": "AA527 CLT-DCA arrived +38, and BTS codes nas_min 26, late_aircraft_min 12 and carrier_min 0 on the flight itself, so NAS is about two thirds of the delay. The 12 late-aircraft min come from AA2997 MSY-CLT (+49; carrier 18, NAS 5, late aircraft 26), which passed only 20 min on. That chain runs back to AA2030 CLT-MSY, whose 18 late-aircraft min are unexplained because its inbound AA3297 SAT-CLT arrived 18 min early. Even if all 12 inherited min were the airline's, NAS stays the larger share, so I call it not_controllable. TailChain's untraceable reflects the unresolved root, but the flight's own coding is enough to decide.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 5515,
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
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:2976:ORD",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:18:44Z"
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
 "lock_wait_ms": 1103,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:2976:ORD", "verdict": "controllable", "confidence": 0.9, "rationale": "AA2976 ORD-CLT arrived +615, and BTS codes carrier_min 511 on this flight itself (late_aircraft_min 104, NAS 0, weather 0), which is 83% of the delay and the airline's own. The other 104 min were inherited from AA2131 SAN-ORD (+113) and AA2131 ORD-SAN (+118), where BTS gives carrier 7 and 1 and NAS 7. The start of that inherited delay is uncoded, but it is small beside the 511 carrier minutes, so the verdict does not depend on it. I disagree with TailChain's untraceable because the flight's own coding settles it.", "legs": [{"leg_id": "2026-09-21:AA:2976:ORD", "role": "root"}, {"leg_id": "2026-09-21:AA:2131:SAN", "role": "chain"}, {"leg_id": "2026-09-21:AA:2131:ORD", "role": "chain"}]}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-a"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:2976:ORD",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:AA:2976:ORD@agent-a#1",
 "seq": 1,
 "commit": 44,
 "at": "2026-12-11T17:08:51Z",
 "verdict": "controllable",
 "confidence": 0.9,
 "rationale": "AA2976 ORD-CLT arrived +615, and BTS codes carrier_min 511 on this flight itself (late_aircraft_min 104, NAS 0, weather 0), which is 83% of the delay and the airline's own. The other 104 min were inherited from AA2131 SAN-ORD (+113) and AA2131 ORD-SAN (+118), where BTS gives carrier 7 and 1 and NAS 7. The start of that inherited delay is uncoded, but it is small beside the 511 carrier minutes, so the verdict does not depend on it. I disagree with TailChain's untraceable because the flight's own coding settles it.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1605,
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
 "by": "agent-a",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:F9:3283:DFW",
   "lease": {
    "by": "agent-a",
    "until": "2026-12-11T17:18:53Z"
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
 "lock_wait_ms": 1121,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:F9:3283:DFW", "verdict": "untraceable", "confidence": 0.8, "rationale": "F93283 DFW-PHX arrived +1060 and BTS codes late_aircraft_min 1057 (NAS 3, carrier 0), so nearly all of it was inherited. The previous leg on tail N391FR in the data, F91267 SLC-LAX, does not connect to DFW, so the trace ends at no_link (aircraft swap or conflicting tail record). A 1057 min late-aircraft delay points to an earlier disruption, but nothing in this data shows what it was or who caused it.", "legs": [{"leg_id": "2026-09-21:F9:3283:DFW", "role": "context"}, {"leg_id": "2026-09-21:F9:1267:SLC", "role": "context"}]}`

**Tool call:** `ledger_summary` `{}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:F9:3283:DFW",
 "by": "agent-a",
 "id": "judgment:why:2026-09-21:F9:3283:DFW@agent-a#1",
 "seq": 1,
 "commit": 47,
 "at": "2026-12-11T17:08:59Z",
 "verdict": "untraceable",
 "confidence": 0.8,
 "rationale": "F93283 DFW-PHX arrived +1060 and BTS codes late_aircraft_min 1057 (NAS 3, carrier 0), so nearly all of it was inherited. The previous leg on tail N391FR in the data, F91267 SLC-LAX, does not connect to DFW, so the trace ends at no_link (aircraft swap or conflicting tail record). A 1057 min late-aircraft delay points to an earlier disruption, but nothing in this data shows what it was or who caused it.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 918,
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
 "commits": 47,
 "quorum": 2,
 "docket": 12,
 "source": "bundles/demo.rl",
 "judgments": {
  "total": 23,
  "current": 23,
  "superseded": 0,
  "decisions_judged": 12
 },
 "verdicts": {
  "untraceable": 11,
  "controllable": 4,
  "not_controllable": 8
 },
 "between_agents": {
  "decisions_with_2_or_more": 11,
  "unanimous": 11,
  "n": 11,
  "agree": 11,
  "rate": 1,
  "counted_as": "pairs of current Judgments by different agents on the same Decision"
 },
 "with_tailchain": {
  "n": 23,
  "agree": 17,
  "rate": 0.739
 },
 "with_rules": {
  "soft_slack_aware": {
   "n": 23,
   "agree": 17,
   "rate": 0.739
  },
  "hard_bts_codes_v1": {
   "n": 23,
   "agree": 15,
   "rate": 0.652
  },
  "where_rule_verdicts_differ": {
   "judgments": 2,
   "soft": 2,
   "hard": 0,
   "neither": 0
  },
  "root_leg": {
   "judgments_naming_a_root": 17,
   "soft": 7,
   "hard": 3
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
   "n": 11,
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
   "n": 7,
   "agree_with_tailchain": 4
  },
  {
   "confidence": "0.70-0.85",
   "n": 10,
   "agree_with_tailchain": 9
  },
  {
   "confidence": "0.85-1.00",
   "n": 6,
   "agree_with_tailchain": 4
  }
 ],
 "agents": {
  "agent-a": {
   "model": "claude sonnet (Claude Code -p)",
   "current": 8,
   "superseded": 0,
   "verdicts": {
    "untraceable": 4,
    "controllable": 1,
    "not_controllable": 3
   },
   "mean_confidence": 0.725,
   "agree_with_tailchain": 5
  },
  "agent-b": {
   "model": "claude sonnet (Claude Code -p)",
   "current": 7,
   "superseded": 0,
   "verdicts": {
    "untraceable": 4,
    "controllable": 1,
    "not_controllable": 2
   },
   "mean_confidence": 0.721,
   "agree_with_tailchain": 6
  },
  "agent-c": {
   "model": "claude sonnet (Claude Code -p)",
   "current": 8,
   "superseded": 0,
   "verdicts": {
    "controllable": 2,
    "untraceable": 3,
    "not_controllable": 3
   },
   "mean_confidence": 0.737,
   "agree_with_tailchain": 6
  }
 },
 "claims": {
  "total": 24,
  "released": 23,
  "live": 1,
  "expired": 0,
  "taken": 24
 },
 "store": "bundles/demo.rl"
}
```
</details>

**Answer:**

I judged 8 decisions, and the ledger shows agent-a with 8 current judgments.
I agreed with TailChain on 5 of 8. I disagreed on AA527 CLT and AA2976 ORD, where the flight's own BTS coding settled it. The third disagreement was WN786 BWI.
I was least sure of WN786 BWI→BNA (0.5). I called it not_controllable because NAS was 30 of its 52 min. But the 16 late-aircraft min might trace to carrier delay on WN1322, and the walk ends at an inbound that was under 15 min late.

_Real run of Claude Code (`claude -p`, model sonnet) against `tailchain mcp --store bundles/demo.rl --ledger stores/ledger`, unedited: 18 turns, $0.21._
