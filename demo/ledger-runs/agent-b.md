# Judgment Ledger run: agent-b

**Question:** You are agent-b, one of three agents adjudicating, in a shared Judgment Ledger, the flight delays TailChain could not settle on its own. TailChain traces a late flight back along its aircraft to the leg where the delay started, by two rules: the soft slack-aware rule (TailChain's verdict; a scheduled turn can absorb an inbound delay) and the hard bts-codes-v1 rule (follows BTS's late-aircraft codes back). These Decisions are flagged needs_judgment: the rules disagree, or the walk stops before a cause.

Repeat up to 8 times: call open_judgments (limit 1); if claimed is empty, stop. For the claimed Decision, read its evidence (both rules' roots and verdicts, the path with BTS's own delay minutes per leg, where an untraced walk stops); call why_late or precedents only if you need more. Decide: controllable (the airline's own delay: carrier, or cancel code A), not_controllable (NAS, weather or security) or untraceable (this data cannot tell). Then call record_judgment with decision_id, verdict, confidence (0 to 1; lower it when the evidence is thin), a rationale of 2 to 4 sentences quoting BTS minutes and leg ids, and legs: the leg you hold the delay started on (role root), legs it passed through (role chain), others you relied on (role context). You may disagree with TailChain and with either rule; say why.

Finally call ledger_summary and end with three lines: how many you judged, how often you agreed with TailChain, and the case you were least sure of.

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AA:2953:DCA",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:17:07Z"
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
 "lock_wait_ms": 5453,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:2953:DCA", "verdict": "controllable", "confidence": 0.65, "rationale": "AA2953 DCA arrived +16 with BTS minutes carrier 7, NAS 7, late-aircraft 2. The inbound AA2680 BTV arrived +57 but the scheduled turn (10:46 to 12:26 UTC, 100 min) absorbed it, so only about 11 min passed on, which agrees with the soft rule's root at the asked leg. Carrier ties NAS at 7 min, so the call rests on a thin margin plus the 2 late-aircraft minutes inherited from the carrier-coded BTV leg (carrier_min 40).", "legs": [{"leg_id": "2026-09-21:AA:2953:DCA", "role": "root"}, {"leg_id": "2026-09-21:AA:2680:BTV", "role": "context"}], "by": "agent-b"}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:2953:DCA",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:AA:2953:DCA@agent-b#1",
 "seq": 1,
 "commit": 7,
 "at": "2026-12-11T17:07:17Z",
 "verdict": "controllable",
 "confidence": 0.65,
 "rationale": "AA2953 DCA arrived +16 with BTS minutes carrier 7, NAS 7, late-aircraft 2. The inbound AA2680 BTV arrived +57 but the scheduled turn (10:46 to 12:26 UTC, 100 min) absorbed it, so only about 11 min passed on, which agrees with the soft rule's root at the asked leg. Carrier ties NAS at 7 min, so the call rests on a thin margin plus the 2 late-aircraft minutes inherited from the carrier-coded BTV leg (carrier_min 40).",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 3135,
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
   "decision_id": "why:2026-09-21:UA:2100:STL",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:17:19Z"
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
 "lock_wait_ms": 1073,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Answer:**

Own-leg BTS minutes are NAS 39, and the inbound's delay was absorbed (passed 0).

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:UA:2100:STL", "verdict": "not_controllable", "confidence": 0.85, "rationale": "UA2100 STL arrived +39 and BTS codes all 39 min as NAS (carrier 0, late-aircraft 0), so the delay is coded on the leg itself. The inbound UA1297 DEN was +62 late but passed_min 0 (absorbed 62 by the turn, 04:31 to 13:42 UTC overnight), so the hard rule's walk to 2026-09-20:UA:1297:DEN is not needed; both roots are NAS anyway and the verdict is the same.", "legs": [{"leg_id": "2026-09-21:UA:2100:STL", "role": "root"}, {"leg_id": "2026-09-20:UA:1297:DEN", "role": "context"}], "by": "agent-b"}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:UA:2100:STL",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:UA:2100:STL@agent-b#1",
 "seq": 1,
 "commit": 12,
 "at": "2026-12-11T17:07:27Z",
 "verdict": "not_controllable",
 "confidence": 0.85,
 "rationale": "UA2100 STL arrived +39 and BTS codes all 39 min as NAS (carrier 0, late-aircraft 0), so the delay is coded on the leg itself. The inbound UA1297 DEN was +62 late but passed_min 0 (absorbed 62 by the turn, 04:31 to 13:42 UTC overnight), so the hard rule's walk to 2026-09-20:UA:1297:DEN is not needed; both roots are NAS anyway and the verdict is the same.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 2879,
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
    "until": "2026-12-11T17:17:30Z"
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
 "lock_wait_ms": 1279,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `why_late` `{"leg_id": "2026-09-21:AA:2953:MEM"}`

<details><summary>Result of <code>why_late</code></summary>

```json
{
 "decision": "not_late",
 "summary": "AA2953 MEM→DCA arrived +12 min: not late (under 15 min), nothing to explain.",
 "root": null,
 "confidence": "high",
 "verify": ".venv/bin/python -m tailchain.cli why 2026-09-21:AA:2953:MEM --json",
 "needs_judgment": false,
 "end": null,
 "chain": [
  {
   "leg_id": "2026-09-21:AA:2953:MEM",
   "role": "asked",
   "arr_delay": 12,
   "bts": "none",
   "passed_min": null,
   "added": null
  }
 ],
 "rules": {
  "hard": "bts-codes-v1",
  "soft": "slack-aware",
  "agree": true,
  "hard_root": null
 },
 "open": "web/?leg=2026-09-21:AA:2953:MEM",
 "leg_id": "2026-09-21:AA:2953:MEM",
 "found": true,
 "status": "not late",
 "reason": null,
 "path": [
  {
   "hops": 0,
   "leg_id": "2026-09-21:AA:2953:MEM",
   "tail": "N827AW",
   "carrier": "AA",
   "flight": "2953",
   "origin": "MEM",
   "dest": "DCA",
   "sched_dep_utc": "2026-09-21T15:40:00",
   "sched_arr_utc": "2026-09-21T17:57:00",
   "dep_delay": 30,
   "arr_delay": 12,
   "cancelled": false,
   "cancel_code": null,
   "late_aircraft_min": null,
   "carrier_min": null,
   "weather_min": null,
   "nas_min": null,
   "security_min": null,
   "bts": "none"
  },
  {
   "hops": 1,
   "leg_id": "2026-09-21:AA:2953:DCA",
   "tail": "N827AW",
   "carrier": "AA",
   "flight": "2953",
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
   "turn_gap_min": 40,
   "min_turn_min": 55,
   "slack_min": -15,
   "absorbed_min": 0,
   "passed_min": 16,
   "is_root": false,
   "bts": "none"
  },
  {
   "hops": 2,
   "leg_id": "2026-09-21:AA:2680:BTV",
   "tail": "N827AW",
   "carrier": "AA",
   "flight": "2680",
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
   "turn_gap_min": 100,
   "min_turn_min": 54,
   "slack_min": 46,
   "absorbed_min": 46,
   "passed_min": 11,
   "is_root": false,
   "bts": "none"
  },
  {
   "hops": 3,
   "leg_id": "2026-09-20:AA:1780:DCA",
   "tail": "N827AW",
   "carrier": "AA",
   "flight": "1780",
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
   "turn_gap_min": 301,
   "min_turn_min": 55,
   "slack_min": 246,
   "absorbed_min": 80,
   "passed_min": 0,
   "is_root": false,
   "bts": "none"
  },
  {
   "hops": 4,
   "leg_id": "2026-09-20:AA:1944:TPA",
   "tail": "N827AW",
   "carrier": "AA",
   "flight": "1944",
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
   "turn_gap_min": 55,
   "min_turn_min": 54,
   "slack_min": 1,
   "absorbed_min": 1,
   "passed_min": 92,
   "is_root": false,
   "bts": "none"
  },
  {
   "hops": 5,
   "leg_id": "2026-09-20:AA:1944:DCA",
   "tail": "N827AW",
   "carrier": "AA",
   "flight": "1944",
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
   "turn_gap_min": 42,
   "min_turn_min": 52,
   "slack_min": -10,
   "absorbed_min": 0,
   "passed_min": 110,
   "is_root": false,
   "bts": "none"
  },
  {
   "hops": 6,
   "leg_id": "2026-09-20:AA:2916:RSW",
   "tail": "N827AW",
   "carrier": "AA",
   "flight": "2916",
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
   "turn_gap_min": 83,
   "min_turn_min": 54,
   "slack_min": 29,
   "absorbed_min": 29,
   "passed_min": 116,
   "is_root": false,
   "bts": "none"
  }
 ],
 "evidence": {
  "cypher": "queries/why_late.cypher",
  "pattern": "(l)<-[:NEXT_ON_TAIL*1..6]-(u)",
  "anchor": "2026-09-21:AA:2953:MEM",
  "path_leg_ids": [
   "2026-09-21:AA:2953:MEM",
   "2026-09-21:AA:2953:DCA",
   "2026-09-21:AA:2680:BTV",
   "2026-09-20:AA:1780:DCA",
   "2026-09-20:AA:1944:TPA",
   "2026-09-20:AA:1944:DCA",
   "2026-09-20:AA:2916:RSW"
  ],
  "rows_truncated": false
 },
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:2355:DCA", "verdict": "untraceable", "confidence": 0.8, "rationale": "AA2355 DCA\u2192DJT arrived +500 and BTS codes all 500 min as late-aircraft (carrier 0, NAS 0, weather 0), but the tail's previous leg AA2953 MEM\u2192DCA (N827AW) scheduled in at 17:57 UTC, after AA2355's 16:13 scheduled departure, and arrived only +12 (not late). That leg cannot have delayed this departure, so the tail record conflicts (swap or bad tail) and nothing upstream carries 500 min. The data does not say who caused it, so I hold untraceable rather than guess carrier.", "legs": [{"leg_id": "2026-09-21:AA:2355:DCA", "role": "context"}, {"leg_id": "2026-09-21:AA:2953:MEM", "role": "chain"}], "by": "agent-b"}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:2355:DCA",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:AA:2355:DCA@agent-b#1",
 "seq": 1,
 "commit": 18,
 "at": "2026-12-11T17:07:43Z",
 "verdict": "untraceable",
 "confidence": 0.8,
 "rationale": "AA2355 DCA→DJT arrived +500 and BTS codes all 500 min as late-aircraft (carrier 0, NAS 0, weather 0), but the tail's previous leg AA2953 MEM→DCA (N827AW) scheduled in at 17:57 UTC, after AA2355's 16:13 scheduled departure, and arrived only +12 (not late). That leg cannot have delayed this departure, so the tail record conflicts (swap or bad tail) and nothing upstream carries 500 min. The data does not say who caused it, so I hold untraceable rather than guess carrier.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 3542,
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
 "error": "OperationalError: storage locked: stores/ledger/.relate.writer"
}
```
</details>

**Answer:**

Store lock contention; retrying.

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>open_judgments</code></summary>

```json
{
 "by": "agent-b",
 "claimed": [
  {
   "decision_id": "why:2026-09-21:AS:1088:HNL",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:18:02Z"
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
 "lock_wait_ms": 5619,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AS:1088:HNL", "verdict": "untraceable", "confidence": 0.75, "rationale": "AS1088 HNL\u2192KOA arrived +15 (dep +16), all 15 min coded late-aircraft (carrier 0, NAS 0, weather 0). The inbound AS1037 KOA\u2192HNL arrived only +6 and every earlier N495HA leg that day (AS1048 -4, AS1014 -8, AS1003 0, AS1225 -4) was on time, so no upstream leg carries a cause. The 15 min is borderline and the scheduled turn was only about 23 min, so a short turn may have contributed, but BTS gives no cause minutes; I keep it untraceable rather than assign carrier.", "legs": [{"leg_id": "2026-09-21:AS:1037:KOA", "role": "chain"}, {"leg_id": "2026-09-21:AS:1088:HNL", "role": "context"}], "by": "agent-b"}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AS:1088:HNL",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:AS:1088:HNL@agent-b#1",
 "seq": 1,
 "commit": 28,
 "at": "2026-12-11T17:08:10Z",
 "verdict": "untraceable",
 "confidence": 0.75,
 "rationale": "AS1088 HNL→KOA arrived +15 (dep +16), all 15 min coded late-aircraft (carrier 0, NAS 0, weather 0). The inbound AS1037 KOA→HNL arrived only +6 and every earlier N495HA leg that day (AS1048 -4, AS1014 -8, AS1003 0, AS1225 -4) was on time, so no upstream leg carries a cause. The 15 min is borderline and the scheduled turn was only about 23 min, so a short turn may have contributed, but BTS gives no cause minutes; I keep it untraceable rather than assign carrier.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 2068,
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
    "until": "2026-12-11T17:18:13Z"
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
 "lock_wait_ms": 1425,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:UA:1150:DFW", "verdict": "untraceable", "confidence": 0.7, "rationale": "UA1150 DFW arrived +46 with BTS late-aircraft 36, carrier 5, NAS 5, and it inherited it from UA2290 ORD\u2192DFW (+47, passed 38 min). UA2290 itself carries late-aircraft 34, carrier 6, NAS 7, yet its inbound UA1314 SJC\u2192ORD arrived 32 min early and every earlier leg of N25201 is on time, so BTS's 34 late-aircraft minutes have no upstream source in this data. Only 11 to 13 coded minutes per leg are attributable (carrier 6 plus NAS 7, a near tie), so the bulk of the delay is unexplained and I hold untraceable.", "legs": [{"leg_id": "2026-09-21:UA:2290:ORD", "role": "root"}, {"leg_id": "2026-09-21:UA:1314:SJC", "role": "context"}, {"leg_id": "2026-09-21:UA:1150:DFW", "role": "chain"}], "by": "agent-b"}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:UA:1150:DFW",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:UA:1150:DFW@agent-b#1",
 "seq": 1,
 "commit": 32,
 "at": "2026-12-11T17:08:22Z",
 "verdict": "untraceable",
 "confidence": 0.7,
 "rationale": "UA1150 DFW arrived +46 with BTS late-aircraft 36, carrier 5, NAS 5, and it inherited it from UA2290 ORD→DFW (+47, passed 38 min). UA2290 itself carries late-aircraft 34, carrier 6, NAS 7, yet its inbound UA1314 SJC→ORD arrived 32 min early and every earlier leg of N25201 is on time, so BTS's 34 late-aircraft minutes have no upstream source in this data. Only 11 to 13 coded minutes per leg are attributable (carrier 6 plus NAS 7, a near tie), so the bulk of the delay is unexplained and I hold untraceable.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1512,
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
    "until": "2026-12-11T17:18:27Z"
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
 "lock_wait_ms": 4124,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:WN:2158:LAS", "verdict": "untraceable", "confidence": 0.7, "rationale": "WN2158 LAS\u2192DEN arrived +23 with BTS late-aircraft 16, NAS 7, carrier 0. The inbound WN1241 DEN\u2192LAS arrived 10 min early (about 20:25 UTC against a 21:20 scheduled departure) and the whole N284WN day before it was on time or absorbed (WN2494 +12 absorbed 12), so the 16 late-aircraft minutes have no upstream leg. Only the 7 NAS min are attributable to a cause; the 16 min majority is unexplained, so this data cannot say whether the airline caused it.", "legs": [{"leg_id": "2026-09-21:WN:2158:LAS", "role": "context"}, {"leg_id": "2026-09-21:WN:1241:DEN", "role": "chain"}], "by": "agent-b"}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:WN:2158:LAS",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:WN:2158:LAS@agent-b#1",
 "seq": 1,
 "commit": 37,
 "at": "2026-12-11T17:08:34Z",
 "verdict": "untraceable",
 "confidence": 0.7,
 "rationale": "WN2158 LAS→DEN arrived +23 with BTS late-aircraft 16, NAS 7, carrier 0. The inbound WN1241 DEN→LAS arrived 10 min early (about 20:25 UTC against a 21:20 scheduled departure) and the whole N284WN day before it was on time or absorbed (WN2494 +12 absorbed 12), so the 16 late-aircraft minutes have no upstream leg. Only the 7 NAS min are attributable to a cause; the 16 min majority is unexplained, so this data cannot say whether the airline caused it.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1587,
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
   "decision_id": "why:2026-09-21:AA:527:CLT",
   "lease": {
    "by": "agent-b",
    "until": "2026-12-11T17:18:37Z"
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
 "lock_wait_ms": 1220,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:AA:527:CLT", "verdict": "not_controllable", "confidence": 0.6, "rationale": "AA527 CLT\u2192DCA arrived +38 with BTS NAS 26, late-aircraft 12, carrier 0, so 26 of 38 min are coded NAS on this leg itself. The 12 late-aircraft min come via AA2997 MSY\u2192CLT (+49, carrier 18, NAS 5, passed 20), which is carrier-coded, and AA2030 CLT\u2192MSY (late-aircraft 18, carrier 3) has no upstream source because AA3297 SAT\u2192CLT arrived 18 min early. I disagree with untraceable: the majority is attributable to NAS, but the carrier-coded inherited share keeps confidence modest.", "legs": [{"leg_id": "2026-09-21:AA:527:CLT", "role": "root"}, {"leg_id": "2026-09-21:AA:2997:MSY", "role": "chain"}, {"leg_id": "2026-09-21:AA:2030:CLT", "role": "chain"}], "by": "agent-b"}`

**Tool call:** `open_judgments` `{"limit": 1, "by": "agent-b"}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:AA:527:CLT",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:AA:527:CLT@agent-b#1",
 "seq": 1,
 "commit": 42,
 "at": "2026-12-11T17:08:46Z",
 "verdict": "not_controllable",
 "confidence": 0.6,
 "rationale": "AA527 CLT→DCA arrived +38 with BTS NAS 26, late-aircraft 12, carrier 0, so 26 of 38 min are coded NAS on this leg itself. The 12 late-aircraft min come via AA2997 MSY→CLT (+49, carrier 18, NAS 5, passed 20), which is carrier-coded, and AA2030 CLT→MSY (late-aircraft 18, carrier 3) has no upstream source because AA3297 SAT→CLT arrived 18 min early. I disagree with untraceable: the majority is attributable to NAS, but the carrier-coded inherited share keeps confidence modest.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 2466,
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
    "until": "2026-12-11T17:18:55Z"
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
 "lock_wait_ms": 7965,
 "next": "record_judgment for each claimed decision_id",
 "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `record_judgment` `{"decision_id": "why:2026-09-21:F9:3283:DFW", "verdict": "untraceable", "confidence": 0.8, "rationale": "F93283 DFW\u2192PHX arrived +1060 (dep +1057, about 17.6 h) with BTS late-aircraft 1057, NAS 3, carrier 0. The tail N391FR's previous leg in the data, F91267 SLC\u2192LAX, does not connect to DFW, so the chain is broken (swap or conflicting tail record) and no upstream leg or cause minutes are available. A delay this long suggests an overnight or aircraft problem, but that is a guess; the data cannot tell who caused it.", "legs": [{"leg_id": "2026-09-21:F9:3283:DFW", "role": "context"}, {"leg_id": "2026-09-21:F9:1267:SLC", "role": "context"}], "by": "agent-b"}`

**Tool call:** `ledger_summary` `{}`

<details><summary>Result of <code>record_judgment</code></summary>

```json
{
 "decision_id": "why:2026-09-21:F9:3283:DFW",
 "by": "agent-b",
 "id": "judgment:why:2026-09-21:F9:3283:DFW@agent-b#1",
 "seq": 1,
 "commit": 48,
 "at": "2026-12-11T17:09:01Z",
 "verdict": "untraceable",
 "confidence": 0.8,
 "rationale": "F93283 DFW→PHX arrived +1060 (dep +1057, about 17.6 h) with BTS late-aircraft 1057, NAS 3, carrier 0. The tail N391FR's previous leg in the data, F91267 SLC→LAX, does not connect to DFW, so the chain is broken (swap or conflicting tail record) and no upstream leg or cause minutes are available. A delay this long suggests an overnight or aircraft problem, but that is a guess; the data cannot tell who caused it.",
 "written": true,
 "supersedes": null,
 "lock_wait_ms": 1372,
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
  "untraceable": 12,
  "controllable": 4,
  "not_controllable": 8
 },
 "between_agents": {
  "decisions_with_2_or_more": 12,
  "unanimous": 12,
  "n": 12,
  "agree": 12,
  "rate": 1,
  "counted_as": "pairs of current Judgments by different agents on the same Decision"
 },
 "with_tailchain": {
  "n": 24,
  "agree": 18,
  "rate": 0.75
 },
 "with_rules": {
  "soft_slack_aware": {
   "n": 24,
   "agree": 18,
   "rate": 0.75
  },
  "hard_bts_codes_v1": {
   "n": 24,
   "agree": 16,
   "rate": 0.667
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
   "n": 12,
   "agree_with_tailchain": 10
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
   "n": 11,
   "agree_with_tailchain": 10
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
   "current": 8,
   "superseded": 0,
   "verdicts": {
    "untraceable": 5,
    "controllable": 1,
    "not_controllable": 2
   },
   "mean_confidence": 0.731,
   "agree_with_tailchain": 7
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

Status: all 8 of my judgments are recorded and the docket is empty. I just pulled the ledger summary, so what's left is the final report.

1. **Judged:** 8 Decisions (1 controllable, 2 not_controllable, 5 untraceable).
2. **Agreement with TailChain:** 7 of 8 (87.5%), per the ledger's `agent-b` count. The one disagreement was AA527 CLT, where TailChain said untraceable and I said not_controllable. Across all agents, the 12 Decisions with two or more judgments were unanimous.
3. **Least sure of:** `why:2026-09-21:AA:527:CLT` at 0.60. It has NAS 26 of 38 minutes on its own leg, but the 12 late-aircraft minutes it inherited trace back to a carrier-coded leg, AA2997 MSY, with carrier 18. AA2953 DCA, a carrier 7 vs NAS 7 tie, was close behind at 0.65.

_Real run of Claude Code (`claude -p`, model sonnet) against `tailchain mcp --store bundles/demo.rl --ledger stores/ledger`, unedited: 20 turns, $0.23._
