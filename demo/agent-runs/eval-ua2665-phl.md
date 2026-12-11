# Agent eval example: UA2665: record-only arm cannot tell, graph arm traces the root

## Arm A: flight record only

**Question:** My flight UA2665 from PHL to ORD on 2026-09-19 was 205 min late and the airline said 'late aircraft'. Was it the airline's own delay? Answer with exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or CANNOT_TELL.

**Tool call:** `flight_record` `{"flight": "UA2665", "date": "2026-09-19"}`

<details><summary>Result of <code>flight_record</code></summary>

```json
{
 "flights": [
  {
   "id": "2026-09-19:UA:2665:ORD",
   "date": "2026-09-19",
   "carrier": "UA",
   "flight": "2665",
   "tail": "N37567",
   "origin": "ORD",
   "dest": "IAH",
   "sched_dep_utc": "2026-09-20T02:35:00",
   "sched_arr_utc": "2026-09-20T05:26:00",
   "dep_utc": "2026-09-20T02:53:00",
   "arr_utc": "2026-09-20T05:44:00",
   "dep_delay": 18,
   "arr_delay": 18,
   "cancelled": false,
   "cancel_code": null,
   "diverted": false,
   "carrier_min": 3,
   "weather_min": 0,
   "nas_min": 0,
   "security_min": 0,
   "late_aircraft_min": 15
  },
  {
   "id": "2026-09-19:UA:2665:PHL",
   "date": "2026-09-19",
   "carrier": "UA",
   "flight": "2665",
   "tail": "N27258",
   "origin": "PHL",
   "dest": "ORD",
   "sched_dep_utc": "2026-09-19T22:56:00",
   "sched_arr_utc": "2026-09-20T01:26:00",
   "dep_utc": "2026-09-20T01:44:00",
   "arr_utc": "2026-09-20T04:51:00",
   "dep_delay": 168,
   "arr_delay": 205,
   "cancelled": false,
   "cancel_code": null,
   "diverted": false,
   "carrier_min": 0,
   "weather_min": 0,
   "nas_min": 37,
   "security_min": 0,
   "late_aircraft_min": 168
  }
 ]
}
```
</details>

**Answer:**

The PHL→ORD leg's record shows a 205 min arrival delay, and its BTS cause minutes are:

- Late aircraft: 168 min
- NAS (air traffic or airport system): 37 min
- Carrier: 0 min
- Weather: 0 min

The airline's "late aircraft" label matches the data, but it doesn't settle whether the delay was the airline's own fault. BTS counts late-arriving aircraft as its own category, separate from carrier-caused delay. The record says the incoming plane (tail N27258) was late. It doesn't say why. That earlier delay could have been the airline's own doing, such as maintenance or crew problems. It could also have come from weather or air traffic control. The 37 min of NAS delay is not controllable by the airline. The 168 min of late-aircraft delay can't be classified from this record alone.

I didn't check the inbound flight that tail N27258 flew before this one. Its delay causes would show where the 168 min started.

CANNOT_TELL

_Arm A (flight record only), sonnet, 2 turns, $0.01. Final word: CANNOT_TELL. Gold (bts-codes-v1): NOT_CONTROLLABLE. TailChain's slack-aware verdict: NOT_CONTROLLABLE._

## Arm B: TailChain graph

**Question:** My flight UA2665 from PHL to ORD on 2026-09-19 was 205 min late and the airline said 'late aircraft'. Was it the airline's own delay? Answer with exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or CANNOT_TELL.

**Tool call:** `why_late` `{"flight": "UA2665", "date": "2026-09-19"}`

<details><summary>Result of <code>why_late</code></summary>

```json
{
 "found": false,
 "candidates": [
  "2026-09-19:UA:2665:PHL",
  "2026-09-19:UA:2665:ORD"
 ],
 "candidates_total": 2,
 "error": "2 legs match UA2665 on 2026-09-19; pass one candidate's leg_id",
 "store": "bundles/demo.rl"
}
```
</details>

**Tool call:** `why_late` `{"leg_id": "2026-09-19:UA:2665:PHL"}`

<details><summary>Result of <code>why_late</code></summary>

```json
{
 "decision": "not_controllable",
 "summary": "UA2665 PHL→ORD arrived +205 min late; it started 2 flights back (11 h 41 min earlier, scheduled) on UA587 SNA→ORD: an air-traffic (NAS) delay of 202 min, so it was not the airline's own delay (BTS: NAS) (+17 min added on UA2430 ORD→PHL, BTS: carrier 36).",
 "root": {
  "leg_id": "2026-09-19:UA:587:SNA",
  "cause": "NAS",
  "minutes": 202,
  "hops_back": 2,
  "cancel_code": null,
  "span_min": 701,
  "cause_label": "air traffic (NAS): not the airline's"
 },
 "confidence": "high",
 "verify": ".venv/bin/python -m tailchain.cli why 2026-09-19:UA:2665:PHL --json",
 "needs_judgment": false,
 "end": null,
 "chain": [
  {
   "leg_id": "2026-09-19:UA:587:SNA",
   "role": "root",
   "arr_delay": 202,
   "bts": "agrees",
   "passed_min": 173,
   "added": null
  },
  {
   "leg_id": "2026-09-19:UA:2430:ORD",
   "role": "inherited",
   "arr_delay": 190,
   "bts": "agrees",
   "passed_min": 184,
   "added": {
    "minutes": 17,
    "bts": "carrier 36"
   }
  },
  {
   "leg_id": "2026-09-19:UA:2665:PHL",
   "role": "asked",
   "arr_delay": 205,
   "bts": "agrees",
   "passed_min": null,
   "added": null
  }
 ],
 "rules": {
  "hard": "bts-codes-v1",
  "soft": "slack-aware",
  "agree": true,
  "hard_root": {
   "leg_id": "2026-09-19:UA:587:SNA",
   "cause": "NAS",
   "hops_back": 2
  }
 },
 "open": "web/?leg=2026-09-19:UA:2665:PHL",
 "leg_id": "2026-09-19:UA:2665:PHL",
 "found": true,
 "status": "late",
 "reason": "NAS delay at SNA",
 "path": [
  {
   "hops": 0,
   "leg_id": "2026-09-19:UA:2665:PHL",
   "tail": "N27258",
   "carrier": "UA",
   "flight": "2665",
   "origin": "PHL",
   "dest": "ORD",
   "sched_dep_utc": "2026-09-19T22:56:00",
   "sched_arr_utc": "2026-09-20T01:26:00",
   "dep_delay": 168,
   "arr_delay": 205,
   "cancelled": false,
   "cancel_code": null,
   "late_aircraft_min": 168,
   "carrier_min": 0,
   "weather_min": 0,
   "nas_min": 37,
   "security_min": 0,
   "bts": "agrees"
  },
  {
   "hops": 1,
   "leg_id": "2026-09-19:UA:2430:ORD",
   "tail": "N27258",
   "carrier": "UA",
   "flight": "2430",
   "origin": "ORD",
   "dest": "PHL",
   "sched_dep_utc": "2026-09-19T19:30:00",
   "sched_arr_utc": "2026-09-19T21:54:00",
   "dep_delay": 209,
   "arr_delay": 190,
   "cancelled": false,
   "cancel_code": null,
   "late_aircraft_min": 154,
   "carrier_min": 36,
   "weather_min": 0,
   "nas_min": 0,
   "security_min": 0,
   "turn_gap_min": 62,
   "min_turn_min": 56,
   "slack_min": 6,
   "absorbed_min": 6,
   "
... (truncated here; the full result is the tool's JSON)
```
</details>

**Answer:**

No, it wasn't the airline's own delay. The delay traces back to an air-traffic (NAS) delay, which isn't the airline's responsibility.

- **Root cause:** UA587 SNA→ORD arrived 202 min late, and BTS codes all 202 min as NAS. This was the earlier leg on the same aircraft (tail N27258), two flights before yours.
- **Middle leg:** UA2430 ORD→PHL carried the delay forward. It had 6 min of slack and passed 184 min on. It also added 17 min of its own, which BTS codes as carrier delay (36 min carrier).
- **Your flight:** UA2665 PHL→ORD arrived 205 min late. BTS records 168 min of that as late-aircraft delay and 37 min as NAS.

The airline's "late aircraft" label is accurate, but the original cause was NAS. The small carrier-coded addition on UA2430 doesn't change that. Both root-cause rules agree, and confidence is high.

Verify with: `.venv/bin/python -m tailchain.cli why 2026-09-19:UA:2665:PHL --json`

NOT_CONTROLLABLE

_Arm B (TailChain graph), sonnet, 3 turns, $0.02. Final word: NOT_CONTROLLABLE. Gold (bts-codes-v1): NOT_CONTROLLABLE. TailChain's slack-aware verdict: NOT_CONTROLLABLE._

