# Agent eval example: UA1483: record-only arm guesses, graph arm declines correctly

## Arm A: flight record only

**Question:** My flight UA1483 from DEN to MTJ on 2026-09-22 was 112 min late and the airline said 'late aircraft'. Was it the airline's own delay? Answer with exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or CANNOT_TELL.

**Tool call:** `flight_record` `{"flight": "UA1483", "date": "2026-09-22"}`

<details><summary>Result of <code>flight_record</code></summary>

```json
{
 "flights": [
  {
   "id": "2026-09-22:UA:1483:DEN",
   "date": "2026-09-22",
   "carrier": "UA",
   "flight": "1483",
   "tail": "N874UA",
   "origin": "DEN",
   "dest": "MTJ",
   "sched_dep_utc": "2026-09-23T01:18:00",
   "sched_arr_utc": "2026-09-23T02:25:00",
   "dep_utc": "2026-09-23T02:55:00",
   "arr_utc": "2026-09-23T04:17:00",
   "dep_delay": 97,
   "arr_delay": 112,
   "cancelled": false,
   "cancel_code": null,
   "diverted": false,
   "carrier_min": 45,
   "weather_min": 0,
   "nas_min": 15,
   "security_min": 0,
   "late_aircraft_min": 52
  }
 ]
}
```
</details>

**Answer:**

The record shows the 112-minute arrival delay was split across several causes, and not all of it was "late aircraft":

- **Late aircraft:** 52 min. This is the inbound plane arriving late. BTS counts it separately from the carrier's own controllable delay.
- **Carrier:** 45 min. This covers things like maintenance, crew, cleaning and fueling, and it is the airline's own responsibility.
- **NAS:** 15 min. This is air traffic control or airport-system delay, which the airline doesn't control.
- **Weather and security:** 0 min each.

So the airline's "late aircraft" explanation covers only about half the delay. Another 45 minutes were attributed to the carrier itself. The late-aircraft minutes may also hide earlier airline-caused delays on the inbound leg. The data doesn't show what caused that earlier delay, so I can't say whether those 52 minutes were controllable.

The delay was therefore partly the airline's own, because 45 of the 112 minutes were carrier-caused.

CONTROLLABLE

_Arm A (flight record only), sonnet, 2 turns, $0.01. Final word: CONTROLLABLE. Gold (bts-codes-v1): CANNOT_TELL. TailChain's slack-aware verdict: CANNOT_TELL._

## Arm B: TailChain graph

**Question:** My flight UA1483 from DEN to MTJ on 2026-09-22 was 112 min late and the airline said 'late aircraft'. Was it the airline's own delay? Answer with exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or CANNOT_TELL.

**Tool call:** `why_late` `{"flight": "UA1483", "date": "2026-09-22"}`

<details><summary>Result of <code>why_late</code></summary>

```json
{
 "decision": "untraceable",
 "summary": "UA1483 DEN→MTJ arrived +112 min late; BTS codes 52 min of it late aircraft, but the inbound UA2651 RNO→DEN arrived +9 min (under 15 late), so the trace ends there and this data cannot say whether the airline caused it (BTS also codes 45 min carrier delay on this flight itself).",
 "root": null,
 "confidence": "low",
 "verify": ".venv/bin/python -m tailchain.cli why 2026-09-22:UA:1483:DEN --json",
 "needs_judgment": true,
 "end": "inbound_uncoded",
 "chain": [
  {
   "leg_id": "2026-09-22:UA:1483:DEN",
   "role": "asked",
   "arr_delay": 112,
   "bts": "disagrees",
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
 "open": "web/?leg=2026-09-22:UA:1483:DEN",
 "leg_id": "2026-09-22:UA:1483:DEN",
 "found": true,
 "status": "late",
 "reason": "no upstream cause: the inbound 2026-09-22:UA:2651:RNO arrived +9 min (under 15)",
 "path": [
  {
   "hops": 0,
   "leg_id": "2026-09-22:UA:1483:DEN",
   "tail": "N874UA",
   "carrier": "UA",
   "flight": "1483",
   "origin": "DEN",
   "dest": "MTJ",
   "sched_dep_utc": "2026-09-23T01:18:00",
   "sched_arr_utc": "2026-09-23T02:25:00",
   "dep_delay": 97,
   "arr_delay": 112,
   "cancelled": false,
   "cancel_code": null,
   "late_aircraft_min": 52,
   "carrier_min": 45,
   "weather_min": 0,
   "nas_min": 15,
   "security_min": 0,
   "bts": "disagrees"
  },
  {
   "hops": 1,
   "leg_id": "2026-09-22:UA:2651:RNO",
   "tail": "N874UA",
   "carrier": "UA",
   "flight": "2651",
   "origin": "RNO",
   "dest": "DEN",
   "sched_dep_utc": "2026-09-22T22:55:00",
   "sched_arr_utc": "2026-09-23T01:18:00",
   "dep_delay": 16,
   "arr_delay": 9,
   "cancelled": false,
   "cancel_code": null,
   "late_aircraft_min": null,
   "carrier_min": null,
   "weather_min": null,
   "nas_min": null,
   "security_min": null,
   "turn_gap_min": 0,
   "min_turn_min": 57,
   "slack_min": -57,
   "absorbed_min": 0,
   "passed_min": 9,
   "is_root": false,
   "bts": "none"
  },
  {
   "hops": 2,
   "leg_id": "2026-09-22:UA:1780:DEN",
   "tail": "N874UA",
   "carrier": "UA",
   "flight": "1780",
   "origin": "DEN",
   "dest": "RNO",
   "sched_dep_utc": "2026-09-22T19:25:00",
   "sched_arr_utc": "2026-09-22T21:48:00",
   "dep_delay": 0,
   "arr_delay": -10,
   "cancelled": false,
   "cancel_code": null,
   "late_aircraft_min": null,
   "carrier_min": null,
   "weather_min": null,
   "nas_min": null,
   "security_
... (truncated here; the full result is the tool's JSON)
```
</details>

**Answer:**

UA1483 (DEN→MTJ, 2026-09-22) arrived 112 min late, and this data can't say whether the airline caused it.

- **Late aircraft:** BTS codes 52 min of the 112 as late aircraft. The inbound flight, UA2651 RNO→DEN on the same tail (N874UA), arrived only 9 min late. That is under the 15-minute threshold, so the trace stops there with no upstream root cause. The airline's "late aircraft" label doesn't hold up in the chain.
- **Carrier delay:** BTS codes 45 min as carrier delay on this flight itself. That is the airline's own responsibility.
- **NAS delay:** BTS codes 15 min as NAS (air traffic system) delay, which is not the airline's.
- **Weather and security:** both are 0 min.
- **Departure:** the flight left 97 min late. The earlier leg's slack was already negative (-57 min), so the 9-min inbound delay was tight against the minimum turn time.

Of the 112 min, 52 are tied to the aircraft's earlier leg with no traceable cause, 45 are carrier-coded, and 15 are NAS. The late-aircraft portion can't be pinned on anyone, and the carrier-coded portion is the airline's. The tool's verdict is "untraceable", with low confidence and needs_judgment set.

Verify with: `.venv/bin/python -m tailchain.cli why 2026-09-22:UA:1483:DEN --json`

CANNOT_TELL

_Arm B (TailChain graph), sonnet, 2 turns, $0.02. Final word: CANNOT_TELL. Gold (bts-codes-v1): CANNOT_TELL. TailChain's slack-aware verdict: CANNOT_TELL._

