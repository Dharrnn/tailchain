# Judgment Ledger run: agent-c

**Question:** You are agent-c, one of three agents adjudicating, in a shared Judgment Ledger, the flight delays TailChain could not settle on its own. TailChain traces a late flight back along its aircraft to the leg where the delay started, by two rules: the soft slack-aware rule (TailChain's verdict; a scheduled turn can absorb an inbound delay) and the hard bts-codes-v1 rule (follows BTS's late-aircraft codes back). These Decisions are flagged needs_judgment: the rules disagree, or the walk stops before a cause.

Repeat up to 8 times: call open_judgments (limit 1); if claimed is empty, stop. For the claimed Decision, read its evidence (both rules' roots and verdicts, the path with BTS's own delay minutes per leg, where an untraced walk stops); call why_late or precedents only if you need more. Decide: controllable (the airline's own delay: carrier, or cancel code A), not_controllable (NAS, weather or security) or untraceable (this data cannot tell). Then call record_judgment with decision_id, verdict, confidence (0 to 1; lower it when the evidence is thin), a rationale of 2 to 4 sentences quoting BTS minutes and leg ids, and legs: the leg you hold the delay started on (role root), legs it passed through (role chain), others you relied on (role context). You may disagree with TailChain and with either rule; say why.

Finally call ledger_summary and end with three lines: how many you judged, how often you agreed with TailChain, and the case you were least sure of.

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-c",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:2953:DCA",
   "lease": {
    "by": "agent-c",
    "until": "2026-12-11T17:24:50Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:AA:2953:DCA",
    "tailchain": {
     "verdict": "controllable",
     "cause": "carrier",
     "confidence": "medium",
     "rules_agree": false,
     "end": null,
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": "2026-09-21:AA:2953:DCA",
      "cause": "carrier",
      "verdict": "controllable"
     },
     "hard": {
      "root_leg_id": "2026-09-21:AA:2680:BTV",
      "cause": "carrier",
      "verdict": "controllable"
     }
    },
    "summary": "AA2953 DCA→MEM arrived +16 min late; it started on this flight itself: a carrier (airline) delay of 7 min, so it was the airline's own delay.",
    "chain": [
     {
      "leg_id": "2026-09-21:AA:2953:DCA",
      "role": "asked",
      "arr_delay": 16,
      "bts": "none",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:AA:2953:DCA",
      "tail": "N827AW",
      "origin": "DCA",
      "dest": "MEM",
      "sched_dep_utc": "2026-09-21T12:26:00",
      "sched_arr_utc": "2026-09-21T15:00:00",
      "dep_delay": 30,
      "arr_delay": 16,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 2,
      "carrier_min": 7,
      "weather_min": 0,
      "nas_min": 7,
      "security_min": 0,
      "bts": "none"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:AA:2680:BTV",
      "tail": "N827AW",
      "origin": "BTV",
      "dest": "DCA",
      "sched_dep_utc": "2026-09-21T09:00:00",
      "sched_arr_utc": "2026-09-21T10:46:00",
      "dep_delay": 40,
      "arr_delay": 57,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 40,
      "weather_min": 0,
      "nas_min": 17,
      "security_min": 0,
      "bts": "none",
      "passed_min": 11,
      "absorbed_min": 46
     },
     {
      "hops": 2,
      "leg_id": "2026-09-20:AA:1780:DCA",
      "tail": "N827AW",
      "origin": "DCA",
      "dest": "BTV",
      "sched_dep_utc": "2026-09-21T02:19:00",
      "sched_arr_utc": "2026-09-21T03:59:00",
      "dep_delay": 80,
      "arr_delay": 80,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 80,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 80
     },
     {
      "hops": 3,
      "leg_id": "2026-09-20:AA:1944:TPA",
      "tail": "N827AW",
      "origin": "TPA",
      "dest": "DCA",
      "sched_dep_utc": "2026-09-20T23:00:00",
      "sched_arr_utc": "2026-09-21T01:24:00",
      "dep_delay": 110,
      "arr_delay": 93,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 91,
      "carrier_min": 2,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 92,
      "absorbed_min": 1
     },
     {
      "hops": 4,
      "leg_id": "2026-09-20:AA:1944:DCA",
      "tail": "N827AW",
      "origin": "DCA",
      "dest": "TPA",
      "sched_dep_utc": "2026-09-20T19:47:00",
      "sched_arr_utc": "2026-09-20T22:18:00",
      "dep_delay": 113,
      "arr_delay": 110,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 104,
      "carrier_min": 6,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 110,
      "absorbed_min": 0
     },
     {
      "hops": 5,
      "leg_id": "2026-09-20:AA:2916:RSW",
      "tail": "N827AW",
      "origin": "RSW",
      "dest": "DCA",
      "sched_dep_utc": "2026-09-20T15:51:00",
      "sched_arr_utc": "2026-09-20T18:24:00",
      "dep_delay": 155,
      "arr_delay": 145,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 94,
      "carrier_min": 51,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 116,
      "absorbed_min": 29
     },
     {
      "hops": 6,
      "leg_id": "2026-09-20:AA:2916:DCA",
      "tail": "N827AW",
      "origin": "DCA",
      "dest": "RSW",
      "sched_dep_utc": "2026-09-20T12:20:00",
      "sched_arr_utc": "2026-09-20T15:11:00",
      "dep_delay": 130,
      "arr_delay": 100,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 100,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 100,
      "absorbed_min": 0
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:AA:2953:DCA --json"
   }
  }
 ],
 "still_open": 10,
 "lock_wait_ms": 3576,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:2953:DCA", "verdict": "controllable", "confidence": 0.8, "rationale": "AA2953 DCA\u2192MEM arrived +16 (dep +30) with BTS carrier_min 7, nas_min 7, late_aircraft_min 2. The inbound AA2680 BTV\u2192DCA arrived +57, but the scheduled turn (10:46 to 12:26, 100 min) absorbed all but 11 min, so the soft root on AA2953 itself is right. The hard root AA2680:BTV is also carrier (40 min), so both rules give controllable; the only dissent is where the root sits. The leg's own 7 carrier min is the largest coded cause, and NAS 7 is equal, so confidence is not higher.", "legs": [{"leg_id": "2026-09-21:AA:2953:DCA", "role": "root"}, {"leg_id": "2026-09-21:AA:2680:BTV", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:2953:DCA",
 "by": "agent-c",
 "id": "judgment:why:2026-09-21:AA:2953:DCA@agent-c#1",
 "seq": 1,
 "commit": 7,
 "at": "2026-12-11T17:14:59Z",
 "verdict": "controllable",
 "confidence": 0.8,
 "rationale": "AA2953 DCA→MEM arrived +16 (dep +30) with BTS carrier_min 7, nas_min 7, late_aircraft_min 2. The inbound AA2680 BTV→DCA arrived +57, but the scheduled turn (10:46 to 12:26, 100 min) absorbed all but 11 min, so the soft root on AA2953 itself is right. The hard root AA2680:BTV is also carrier (40 min), so both rules give controllable; the only dissent is where the root sits. The leg's own 7 carrier min is the largest coded cause, and NAS 7 is equal, so confidence is not higher.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1579,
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
 "by": "agent-c",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:UA:2100:STL",
   "lease": {
    "by": "agent-c",
    "until": "2026-12-11T17:25:05Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:UA:2100:STL",
    "tailchain": {
     "verdict": "not_controllable",
     "cause": "NAS",
     "confidence": "medium",
     "rules_agree": false,
     "end": null,
     "cites": []
    },
    "rules": {
     "soft": {
      "root_leg_id": "2026-09-21:UA:2100:STL",
      "cause": "NAS",
      "verdict": "not_controllable"
     },
     "hard": {
      "root_leg_id": "2026-09-20:UA:1297:DEN",
      "cause": "NAS",
      "verdict": "not_controllable"
     }
    },
    "summary": "UA2100 STL→SFO arrived +39 min late; it started on this flight itself: an air-traffic (NAS) delay of 39 min, so it was not the airline's own delay (BTS: NAS).",
    "chain": [
     {
      "leg_id": "2026-09-21:UA:2100:STL",
      "role": "asked",
      "arr_delay": 39,
      "bts": "none",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:UA:2100:STL",
      "tail": "N814UA",
      "origin": "STL",
      "dest": "SFO",
      "sched_dep_utc": "2026-09-21T13:42:00",
      "sched_arr_utc": "2026-09-21T18:04:00",
      "dep_delay": 50,
      "arr_delay": 39,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 39,
      "security_min": 0,
      "bts": "none"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-20:UA:1297:DEN",
      "tail": "N814UA",
      "origin": "DEN",
      "dest": "STL",
      "sched_dep_utc": "2026-09-21T02:25:00",
      "sched_arr_utc": "2026-09-21T04:31:00",
      "dep_delay": 43,
      "arr_delay": 62,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 38,
      "carrier_min": 5,
      "weather_min": 0,
      "nas_min": 19,
      "security_min": 0,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 62
     },
     {
      "hops": 2,
      "leg_id": "2026-09-20:UA:2212:STL",
      "tail": "N814UA",
      "origin": "STL",
      "dest": "DEN",
      "sched_dep_utc": "2026-09-20T23:55:00",
      "sched_arr_utc": "2026-09-21T02:22:00",
      "dep_delay": 11,
      "arr_delay": -2,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 3,
      "leg_id": "2026-09-20:UA:488:SFO",
      "tail": "N814UA",
      "origin": "SFO",
      "dest": "STL",
      "sched_dep_utc": "2026-09-20T19:00:00",
      "sched_arr_utc": "2026-09-20T22:59:00",
      "dep_delay": 26,
      "arr_delay": 20,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 15,
      "carrier_min": 5,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "none",
      "passed_min": 19,
      "absorbed_min": 1
     },
     {
      "hops": 4,
      "leg_id": "2026-09-20:UA:1257:PDX",
      "tail": "N814UA",
      "origin": "PDX",
      "dest": "SFO",
      "sched_dep_utc": "2026-09-20T16:00:00",
      "sched_arr_utc": "2026-09-20T17:56:00",
      "dep_delay": 44,
      "arr_delay": 41,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 41,
      "security_min": 0,
      "bts": "none",
      "passed_min": 31,
      "absorbed_min": 10
     },
     {
      "hops": 5,
      "leg_id": "2026-09-19:UA:1812:SFO",
      "tail": "N814UA",
      "origin": "SFO",
      "dest": "PDX",
      "sched_dep_utc": "2026-09-19T23:28:00",
      "sched_arr_utc": "2026-09-20T01:19:00",
      "dep_delay": 7,
      "arr_delay": 9,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 9
     },
     {
      "hops": 6,
      "leg_id": "2026-09-19:UA:2279:RNO",
      "tail": "N814UA",
      "origin": "RNO",
      "dest": "SFO",
      "sched_dep_utc": "2026-09-19T21:14:00",
      "sched_arr_utc": "2026-09-19T22:31:00",
      "dep_delay": -7,
      "arr_delay": 16,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 0,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 16,
      "security_min": 0,
      "bts": "none",
      "passed_min": 13,
      "absorbed_min": 3
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:UA:2100:STL --json"
   }
  }
 ],
 "still_open": 9,
 "lock_wait_ms": 4174,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Answer:**

Own leg has NAS 39 min of its 39 arrival delay; the inbound's 62 min was absorbed by the turn (passed 0). Not controllable.

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:UA:2100:STL", "verdict": "not_controllable", "confidence": 0.85, "rationale": "UA2100 STL\u2192SFO arrived +39 and BTS codes all 39 min as nas_min (carrier 0, late_aircraft 0), so the delay was coded on the leg itself. The inbound UA1297 DEN\u2192STL was +62 but the turn absorbed it (passed_min 0, absorbed 62), so the hard rule's root at DEN (NAS 19, late aircraft 38, carrier 5) does not explain this leg. Both rules give NAS and so not_controllable; I side with the soft root on UA2100:STL.", "legs": [{"leg_id": "2026-09-21:UA:2100:STL", "role": "root"}, {"leg_id": "2026-09-20:UA:1297:DEN", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:UA:2100:STL",
 "by": "agent-c",
 "id": "judgment:why:2026-09-21:UA:2100:STL@agent-c#1",
 "seq": 1,
 "commit": 16,
 "at": "2026-12-11T17:15:18Z",
 "verdict": "not_controllable",
 "confidence": 0.85,
 "rationale": "UA2100 STL→SFO arrived +39 and BTS codes all 39 min as nas_min (carrier 0, late_aircraft 0), so the delay was coded on the leg itself. The inbound UA1297 DEN→STL was +62 but the turn absorbed it (passed_min 0, absorbed 62), so the hard rule's root at DEN (NAS 19, late aircraft 38, carrier 5) does not explain this leg. Both rules give NAS and so not_controllable; I side with the soft root on UA2100:STL.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 6599,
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
 "by": "agent-c",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:WN:786:BWI",
   "lease": {
    "by": "agent-c",
    "until": "2026-12-11T17:25:20Z"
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

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:WN:786:BWI", "verdict": "not_controllable", "confidence": 0.55, "rationale": "WN786 BWI\u2192BNA arrived +52, and BTS codes nas_min 30 on this leg itself, against carrier_min 6 and late_aircraft_min 16. The inbound WN4321 ORF\u2192BWI was only +14 (under the 15 min threshold, so uncoded), so both rules stop there; yet the chain behind it (WN1322:BWI carrier 15, late_aircraft 8) could explain at most part of the 16 late-aircraft min. The largest coded share, 30 of 52 min, is NAS on the asked leg, so I call it not_controllable rather than untraceable, with modest confidence since about 22 min are carrier or carry-over.", "legs": [{"leg_id": "2026-09-21:WN:786:BWI", "role": "root"}, {"leg_id": "2026-09-21:WN:4321:ORF", "role": "chain"}, {"leg_id": "2026-09-21:WN:1322:BWI", "role": "context"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:WN:786:BWI",
 "by": "agent-c",
 "id": "judgment:why:2026-09-21:WN:786:BWI@agent-c#1",
 "seq": 1,
 "commit": 22,
 "at": "2026-12-11T17:15:29Z",
 "verdict": "not_controllable",
 "confidence": 0.55,
 "rationale": "WN786 BWI→BNA arrived +52, and BTS codes nas_min 30 on this leg itself, against carrier_min 6 and late_aircraft_min 16. The inbound WN4321 ORF→BWI was only +14 (under the 15 min threshold, so uncoded), so both rules stop there; yet the chain behind it (WN1322:BWI carrier 15, late_aircraft 8) could explain at most part of the 16 late-aircraft min. The largest coded share, 30 of 52 min, is NAS on the asked leg, so I call it not_controllable rather than untraceable, with modest confidence since about 22 min are carrier or carry-over.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1516,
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
 "by": "agent-c",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AS:1088:HNL",
   "lease": {
    "by": "agent-c",
    "until": "2026-12-11T17:25:31Z"
   },
   "resumed": false,
   "evidence": {
    "leg_id": "2026-09-21:AS:1088:HNL",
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
    "summary": "AS1088 HNL→KOA arrived +15 min late; BTS codes 15 min of it late aircraft, but the inbound AS1037 KOA→HNL arrived +6 min (under 15 late), so the trace ends there and this data cannot say whether the airline caused it.",
    "chain": [
     {
      "leg_id": "2026-09-21:AS:1088:HNL",
      "role": "asked",
      "arr_delay": 15,
      "bts": "disagrees",
      "passed_min": null,
      "added": null
     }
    ],
    "path": [
     {
      "hops": 0,
      "leg_id": "2026-09-21:AS:1088:HNL",
      "tail": "N495HA",
      "origin": "HNL",
      "dest": "KOA",
      "sched_dep_utc": "2026-09-21T20:59:00",
      "sched_arr_utc": "2026-09-21T21:46:00",
      "dep_delay": 16,
      "arr_delay": 15,
      "cancelled": false,
      "cancel_code": null,
      "late_aircraft_min": 15,
      "carrier_min": 0,
      "weather_min": 0,
      "nas_min": 0,
      "security_min": 0,
      "bts": "disagrees"
     },
     {
      "hops": 1,
      "leg_id": "2026-09-21:AS:1037:KOA",
      "tail": "N495HA",
      "origin": "KOA",
      "dest": "HNL",
      "sched_dep_utc": "2026-09-21T19:48:00",
      "sched_arr_utc": "2026-09-21T20:36:00",
      "dep_delay": -6,
      "arr_delay": 6,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 6,
      "absorbed_min": 0
     },
     {
      "hops": 2,
      "leg_id": "2026-09-21:AS:1048:HNL",
      "tail": "N495HA",
      "origin": "HNL",
      "dest": "KOA",
      "sched_dep_utc": "2026-09-21T18:30:00",
      "sched_arr_utc": "2026-09-21T19:16:00",
      "dep_delay": -4,
      "arr_delay": -4,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 3,
      "leg_id": "2026-09-21:AS:1014:LIH",
      "tail": "N495HA",
      "origin": "LIH",
      "dest": "HNL",
      "sched_dep_utc": "2026-09-21T17:12:00",
      "sched_arr_utc": "2026-09-21T17:48:00",
      "dep_delay": -6,
      "arr_delay": -8,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 4,
      "leg_id": "2026-09-21:AS:1003:HNL",
      "tail": "N495HA",
      "origin": "HNL",
      "dest": "LIH",
      "sched_dep_utc": "2026-09-21T16:00:00",
      "sched_arr_utc": "2026-09-21T16:40:00",
      "dep_delay": -2,
      "arr_delay": 0,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 5,
      "leg_id": "2026-09-20:AS:1225:OGG",
      "tail": "N495HA",
      "origin": "OGG",
      "dest": "HNL",
      "sched_dep_utc": "2026-09-21T06:47:00",
      "sched_arr_utc": "2026-09-21T07:27:00",
      "dep_delay": -7,
      "arr_delay": -4,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     },
     {
      "hops": 6,
      "leg_id": "2026-09-20:AS:1216:HNL",
      "tail": "N495HA",
      "origin": "HNL",
      "dest": "OGG",
      "sched_dep_utc": "2026-09-21T05:30:00",
      "sched_arr_utc": "2026-09-21T06:11:00",
      "dep_delay": 0,
      "arr_delay": -1,
      "cancelled": false,
      "cancel_code": null,
      "bts": "none",
      "passed_min": 0,
      "absorbed_min": 0
     }
    ],
    "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:AS:1088:HNL --json"
   }
  }
 ],
 "still_open": 5,
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Answer:**

Late-aircraft 15 min, but the inbound was only +6 and nothing upstream is late. The data can't identify a cause.

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AS:1088:HNL", "verdict": "untraceable", "confidence": 0.8, "rationale": "AS1088 HNL\u2192KOA arrived +15, all 15 min coded late_aircraft_min (carrier, NAS, weather 0). The inbound AS1037 KOA\u2192HNL was only +6 (passed_min 6), and every earlier leg on N495HA back to AS1216:HNL is on time or early (-8 to 0), so no upstream leg carries a coded cause. A 6 min carry-over cannot explain 15 min, so the data cannot say whether the airline caused it; I agree with both rules.", "legs": [{"leg_id": "2026-09-21:AS:1088:HNL", "role": "context"}, {"leg_id": "2026-09-21:AS:1037:KOA", "role": "chain"}, {"leg_id": "2026-09-21:AS:1048:HNL", "role": "chain"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AS:1088:HNL",
 "by": "agent-c",
 "id": "judgment:why:2026-09-21:AS:1088:HNL@agent-c#1",
 "seq": 1,
 "commit": 28,
 "at": "2026-12-11T17:15:41Z",
 "verdict": "untraceable",
 "confidence": 0.8,
 "rationale": "AS1088 HNL→KOA arrived +15, all 15 min coded late_aircraft_min (carrier, NAS, weather 0). The inbound AS1037 KOA→HNL was only +6 (passed_min 6), and every earlier leg on N495HA back to AS1216:HNL is on time or early (-8 to 0), so no upstream leg carries a coded cause. A 6 min carry-over cannot explain 15 min, so the data cannot say whether the airline caused it; I agree with both rules.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 3289,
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
 "by": "agent-c",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:WN:2158:LAS",
   "lease": {
    "by": "agent-c",
    "until": "2026-12-11T17:25:46Z"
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
 "lock_wait_ms": 3728,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:WN:2158:LAS", "verdict": "untraceable", "confidence": 0.7, "rationale": "WN2158 LAS\u2192DEN arrived +23, BTS coding late_aircraft_min 16 and nas_min 7 (carrier 0). The inbound WN1241 DEN\u2192LAS arrived -10 and the upstream legs are on time (WN2494:MCI +12 was fully absorbed), so nothing on N284WN passes 16 min into this leg. The dominant 16 min is a late-aircraft code with no late aircraft behind it, which this data cannot explain; only 7 min (NAS) is attributable, so I keep untraceable, in agreement with both rules.", "legs": [{"leg_id": "2026-09-21:WN:2158:LAS", "role": "context"}, {"leg_id": "2026-09-21:WN:1241:DEN", "role": "chain"}, {"leg_id": "2026-09-21:WN:2494:MCI", "role": "chain"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:WN:2158:LAS",
 "by": "agent-c",
 "id": "judgment:why:2026-09-21:WN:2158:LAS@agent-c#1",
 "seq": 1,
 "commit": 36,
 "at": "2026-12-11T17:15:55Z",
 "verdict": "untraceable",
 "confidence": 0.7,
 "rationale": "WN2158 LAS→DEN arrived +23, BTS coding late_aircraft_min 16 and nas_min 7 (carrier 0). The inbound WN1241 DEN→LAS arrived -10 and the upstream legs are on time (WN2494:MCI +12 was fully absorbed), so nothing on N284WN passes 16 min into this leg. The dominant 16 min is a late-aircraft code with no late aircraft behind it, which this data cannot explain; only 7 min (NAS) is attributable, so I keep untraceable, in agreement with both rules.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 2875,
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
 "by": "agent-c",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:527:CLT",
   "lease": {
    "by": "agent-c",
    "until": "2026-12-11T17:25:57Z"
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
 "lock_wait_ms": 0,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:527:CLT", "verdict": "not_controllable", "confidence": 0.55, "rationale": "AA527 CLT\u2192DCA arrived +38, BTS coding nas_min 26, late_aircraft_min 12, carrier_min 0 on the leg itself. Only the 12 late-aircraft min can come from upstream: AA2997 MSY\u2192CLT (+49; carrier 18, NAS 5, late aircraft 26) passed 20 min, and its root AA2030 CLT\u2192MSY (+21, late aircraft 18, carrier 3) is itself uncoded. So at most 12 of 38 min are possibly the airline's, and the largest attributable share is NAS 26 on the asked leg; I depart from the untraceable verdict of both rules, with modest confidence because the upstream carrier minutes may be part of the 12.", "legs": [{"leg_id": "2026-09-21:AA:527:CLT", "role": "root"}, {"leg_id": "2026-09-21:AA:2997:MSY", "role": "chain"}, {"leg_id": "2026-09-21:AA:2030:CLT", "role": "chain"}]}`

**Tool call:** `open_judgments` `{"limit": 1}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:527:CLT",
 "by": "agent-c",
 "id": "judgment:why:2026-09-21:AA:527:CLT@agent-c#1",
 "seq": 1,
 "commit": 42,
 "at": "2026-12-11T17:16:06Z",
 "verdict": "not_controllable",
 "confidence": 0.55,
 "rationale": "AA527 CLT→DCA arrived +38, BTS coding nas_min 26, late_aircraft_min 12, carrier_min 0 on the leg itself. Only the 12 late-aircraft min can come from upstream: AA2997 MSY→CLT (+49; carrier 18, NAS 5, late aircraft 26) passed 20 min, and its root AA2030 CLT→MSY (+21, late aircraft 18, carrier 3) is itself uncoded. So at most 12 of 38 min are possibly the airline's, and the largest attributable share is NAS 26 on the asked leg; I depart from the untraceable verdict of both rules, with modest confidence because the upstream carrier minutes may be part of the 12.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1907,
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
 "by": "agent-c",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:F9:3283:DFW",
   "lease": {
    "by": "agent-c",
    "until": "2026-12-11T17:26:08Z"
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

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:F9:3283:DFW", "verdict": "untraceable", "confidence": 0.85, "rationale": "F93283 DFW\u2192PHX arrived +1060 (dep +1057), with BTS coding late_aircraft_min 1057 and nas_min 3. The tail's previous leg in the data, F91267 SLC\u2192LAX, does not connect to DFW (no_link), so the path holds only the asked leg and nothing shows where the 1057 min began. A near 18 hour late-aircraft delay with no traceable inbound cannot be assigned to the airline or to the NAS from this data; I agree with both rules.", "legs": [{"leg_id": "2026-09-21:F9:3283:DFW", "role": "context"}, {"leg_id": "2026-09-21:F9:1267:SLC", "role": "context"}]}`

**Tool call:** `ledger_summary` `{}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:F9:3283:DFW",
 "by": "agent-c",
 "id": "judgment:why:2026-09-21:F9:3283:DFW@agent-c#1",
 "seq": 1,
 "commit": 47,
 "at": "2026-12-11T17:16:16Z",
 "verdict": "untraceable",
 "confidence": 0.85,
 "rationale": "F93283 DFW→PHX arrived +1060 (dep +1057), with BTS coding late_aircraft_min 1057 and nas_min 3. The tail's previous leg in the data, F91267 SLC→LAX, does not connect to DFW (no_link), so the path holds only the asked leg and nothing shows where the 1057 min began. A near 18 hour late-aircraft delay with no traceable inbound cannot be assigned to the airline or to the NAS from this data; I agree with both rules.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 2164,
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
  "untraceable": 10,
  "controllable": 4,
  "not_controllable": 9
 },
 "between_agents": {
  "decisions_with_2_or_more": 11,
  "unanimous": 10,
  "n": 11,
  "agree": 10,
  "rate": 0.909,
  "counted_as": "pairs of current Judgments by different agents on the same Decision"
 },
 "with_tailchain": {
  "n": 23,
  "agree": 16,
  "rate": 0.696
 },
 "with_rules": {
  "soft_slack_aware": {
   "n": 23,
   "agree": 16,
   "rate": 0.696
  },
  "hard_bts_codes_v1": {
   "n": 23,
   "agree": 14,
   "rate": 0.609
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
   "n": 11,
   "agree_with_tailchain": 8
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
   "n": 8,
   "agree_with_tailchain": 8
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
   "current": 7,
   "superseded": 0,
   "verdicts": {
    "untraceable": 3,
    "controllable": 1,
    "not_controllable": 3
   },
   "mean_confidence": 0.671,
   "agree_with_tailchain": 4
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

I judged 7 Decisions, and the queue ran out after the seventh.

I agreed with TailChain on 5 of 7. I disagreed on WN786:BWI and AA527:CLT, where I called a mostly-NAS delay not_controllable instead of untraceable.

I was least sure of WN2158:LAS, WN786:BWI and AA527:CLT. WN786:BWI and AA527:CLT were my lowest at 0.55, because 22 and 12 min respectively may be carrier or carry-over. WN2158:LAS was at 0.70, because 16 of its 23 min are coded late aircraft but the inbound arrived early and nothing upstream is late.

_Real run of Claude Code (`claude -p`, model sonnet) against `tailchain mcp --store bundles/demo.rl --ledger stores/ledger`, unedited: 16 turns, $0.16._
