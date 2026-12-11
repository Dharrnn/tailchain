<!-- Type: Explanation -->
# Agent eval: flight record only versus the TailChain graph

- **Status:** Live (measured 2026-12-11)
- **Last reviewed:** 2026-12-11
- **Owner:** dharan

This page explains one measured before/after number: how reliably an agent
answers "was this late flight the airline's own delay?" with and without the
Relate graph. Raw numbers are in
[results/agent_eval_before_after.json](../results/agent_eval_before_after.json).

## Result

On 24 late legs, scored against the independent BTS-codes rule
`bts-codes-v1`, Claude Sonnet answered correctly 13 times out of 24 (54%) with
only the flight's own record, and 24 out of 24 (100%) with the TailChain graph
tools.

| Arm | Tools | Correct | Said CANNOT_TELL | Guessed wrong | Cost |
|---|---|---|---|---|---|
| A: flight record only | `flight_record` | 13/24 | 14 | 2 | $0.32 |
| B: TailChain graph | `why_late`, `flight_lookup`, `precedents`, `blast_radius`, `origins_at`, `worst_root` | 24/24 | 6 | 0 | $0.59 |

Gold counts: 12 NOT_CONTROLLABLE, 6 CONTROLLABLE, 6 CANNOT_TELL.

Which flights flipped:

| | B right | B wrong |
|---|---|---|
| **A right** | 13 | 0 |
| **A wrong** | 11 | 0 |

Arm A confusion (rows are gold, columns are the answer):

| Gold | CONTROLLABLE | NOT_CONTROLLABLE | CANNOT_TELL |
|---|---|---|---|
| CONTROLLABLE (6) | 4 | 1 | 1 |
| NOT_CONTROLLABLE (12) | 0 | 4 | 8 |
| CANNOT_TELL (6) | 1 | 0 | 5 |

Arm B put every flight on the diagonal. Of arm A's 11 misses, 9 were an
honest "cannot tell" on a flight whose cause the graph could trace (8
NOT_CONTROLLABLE, 1 CONTROLLABLE), and 2 were confident wrong guesses. Both
guesses came from the flight's own cause minutes: UA1483 (DEN) answered
CONTROLLABLE and WN1305 (DAL) answered NOT_CONTROLLABLE, and the gold was
CANNOT_TELL and CONTROLLABLE.

Two full transcripts:
[UA1483, where arm A guesses](../demo/agent-runs/eval-ua1483-den.md) and
[UA2665, where arm A cannot tell](../demo/agent-runs/eval-ua2665-phl.md).

## Method

1. **Sample.** From `bundles/demo.rl`, take legs that are not cancelled, dated
   2026-09-19 to 2026-09-22, with `arr_delay >= 60` and BTS
   `late_aircraft_min >= 15`. Sort by `sha256(leg_id)` and keep the first 24.
2. **Gold.** The hard rule `bts-codes-v1`: `graph.bts_rule_root` walks back
   along the tail while each earlier leg is at least 15 min late and returns
   the first leg BTS does not code late-aircraft. `mcp.root_cause` names its
   BTS cause and `mcp.CONTROL` maps it to controllable, not_controllable or
   untraceable. The answer words are CONTROLLABLE, NOT_CONTROLLABLE and
   CANNOT_TELL.
3. **Prompt**, identical for both arms:
   "My flight DL1386 from MIA to ATL on 2026-09-19 was 90 min late and the
   airline said 'late aircraft'. Was it the airline's own delay? Answer with
   exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or
   CANNOT_TELL." The carrier, number, route, date and delay change per leg.
4. **Arms.** Each run is `claude -p --model sonnet --strict-mcp-config` with
   built-in tools off, no user settings, and only that arm's MCP tools
   allowed. Arm A is `tailchain/flat_mcp.py`: one tool returning the leg's
   own row (times, delays, BTS cause minutes, tail) from the same store, with
   no traversal. Arm B is `tailchain mcp --store bundles/demo.rl`.
5. **Score.** The last non-empty line of the final answer, stripped to letters,
   must equal the gold word.

## Reproduce

```bash
export PYTHONPATH=.
.venv/bin/python -m tailchain.agent_eval run     # 48 runs, needs the claude CLI
.venv/bin/python -m tailchain.agent_eval grade   # re-grades saved transcripts, no key
```

The transcripts are in `results/agent_eval_runs/{A,B}/`. `grade` reads only
those and `results/agent_eval_runs/sample.json`.

## Limits

- **n = 24**, one model (Sonnet), one run per leg per arm. With 11 of 11
  discordant pairs favouring arm B, the direction is clear, but the exact
  percentages are not tight: treat 54% as roughly "half" and 100% as "no
  misses in 24", not as a population rate.
- **The gold is a rule, not ground truth.** `bts-codes-v1` trusts BTS's cause
  codes. It says what the data supports, not what physically happened.
- **Arm B's tool is close to the gold by construction.** On these 24 legs
  TailChain's own slack-aware verdict equals the hard-rule gold every time, so
  arm B's 24/24 shows that the agent relays the tool faithfully and that the
  tool's walk gives the information arm A lacks. It does not show the walk is
  right independently of BTS's codes.
- **Arm B's server instructions** tell the agent never to call "untraceable"
  either answer, and its tool result states `decision` directly. Arm A has
  no such guidance. Part of the gap is tool design, not only graph access.
- **CANNOT_TELL is a legitimate answer for arm A.** It is correct for 5 of the
  6 CANNOT_TELL flights. The accuracy gap is mostly arm A declining (9 of its
  11 misses) where the graph could answer; its confident wrong guesses were
  2 of 24.
- **Same session window.** The two arms were interleaved and run minutes
  apart, so model drift between arms is small but not excluded. Other agents
  were editing `tailchain/mcp.py` and `graph.py` in the same checkout, so arm
  B ran the code as it stood at run time, not a pinned commit.
- Selection favours flights BTS codes as late-aircraft, so the sample is the
  hard cases for a flight-status record, by design.
