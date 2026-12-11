<!-- Type: Explanation -->
# Agent eval: flight record only, TailChain tools, and the raw graph

- **Status:** Live (measured 2026-12-11)
- **Last reviewed:** 2026-12-11
- **Owner:** dharan

This page explains one measured comparison: how reliably an agent answers "was
this late flight the airline's own delay?" with no graph, with TailChain's
packaged tools, and with only the raw Relate graph. Raw numbers are in
[results/agent_eval_before_after.json](../results/agent_eval_before_after.json).

## What this does and does not show

- **Arm A** is the no-graph baseline: the flight's own record, nothing else.
- **Arm B** relays a tool that computes the rule. Its `why_late` result carries
  `rules.hard`, the gold rule's own verdict, so 24/24 measures the value of
  packaging the graph walk as a tool, not independent reasoning by the agent.
- **Arm C** gives the agent only Relate's own MCP server on the same file. It
  also scored 24/24, but all 24 runs read a stored TailChain `Decision` node
  (the precomputed verdict) from the graph and relayed it. That is the same
  relay, one layer down, so C is not an independent result either.
- **Arm D** is the honest test of whether an agent given the raw graph finds
  the cause itself: arm C's setup on a copy of the store with the `Decision`
  nodes deleted. It scored 18/24, and 23 of its 24 runs walked `NEXT_ON_TAIL`
  with their own Cypher.

## Result

On 24 late legs, scored against the independent BTS-codes rule
`bts-codes-v1`, Claude Sonnet answered correctly 13 times out of 24 (54%) with
only the flight's own record, 24 out of 24 with the TailChain tools (which
hand it the verdict), 24 out of 24 with the raw graph while stored verdicts
were still in it, and 18 out of 24 (75%) with the raw graph and no stored
verdicts.

| Arm | Tools | Correct | Said CANNOT_TELL | Guessed wrong | Cost |
|---|---|---|---|---|---|
| A: flight record only | `flight_record` | 13/24 | 14 | 2 | $0.32 |
| B: TailChain graph | `why_late`, `flight_lookup`, `precedents`, `blast_radius`, `origins_at`, `worst_root` | 24/24 | 6 | 0 | $0.59 |
| C: raw graph, verdicts present | Relate `read_cypher`, `get_schema` | 24/24 | 6 | 0 | $0.98 |
| D: raw graph, verdicts removed | Relate `read_cypher`, `get_schema` | 18/24 | 7 | 3 | $1.23 |

Gold counts: 12 NOT_CONTROLLABLE, 6 CONTROLLABLE, 6 CANNOT_TELL.

Arm D (raw graph, no stored verdicts) confusion, rows gold, columns answer:

| Gold | CONTROLLABLE | NOT_CONTROLLABLE | CANNOT_TELL |
|---|---|---|---|
| CONTROLLABLE (6) | 4 | 0 | 2 |
| NOT_CONTROLLABLE (12) | 1 | 10 | 1 |
| CANNOT_TELL (6) | 1 | 1 | 4 |

How arm C and arm D used the graph (24 runs each):

| | Walked `NEXT_ON_TAIL` | Own row only | Read a stored `Decision` node |
|---|---|---|---|
| C | 9 | 15 | 24 |
| D | 23 | 1 | 0 |

Against arm A, D was right on 6 flights A missed, wrong on 1 that A got right,
and both missed 5. D's six misses are an agent applying its own judgment where
the hard rule differs (for example reading a partial upstream delay as
"cannot tell"); the gold is a rule, not the only defensible reading.

Which flights flipped from A to B:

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

Arm C and D example transcripts:
[UA2665, arm C reading the stored verdict](../demo/agent-runs/eval-raw-ua2665-phl.md)
and [DL2677, arm D walking the tail and landing on CANNOT_TELL](../demo/agent-runs/eval-raw-dl2677-bos.md).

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
3. **Prompt**, identical for arms A and B:
   "My flight DL1386 from MIA to ATL on 2026-09-19 was 90 min late and the
   airline said 'late aircraft'. Was it the airline's own delay? Answer with
   exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or
   CANNOT_TELL." The carrier, number, route, date and delay change per leg.
   Arms C and D get the same prompt with one sentence in front: "The graph
   holds every US flight leg on 2026-09-19..23 with BTS delay-cause minutes;
   use the tools to answer." They get no walk rule and no hint about
   `NEXT_ON_TAIL` beyond what `get_schema` returns.
4. **Arms.** Each run is `claude -p --model sonnet --strict-mcp-config` with
   built-in tools off, no user settings, and only that arm's MCP tools
   allowed. Arms C and D are `tools/relate serve --database <file> --mcp stdio
   --read-only` with `RELATE_TELEMETRY=off`: Relate's own `read_cypher` and
   `get_schema`, no TailChain tools or rule text. C serves `bundles/demo.rl`;
   D serves a copy made with `relate clone` and
   `MATCH (d:Decision) DETACH DELETE d`, built by
   `agent_eval._verdictless_store`. Arm A is `tailchain/flat_mcp.py`: one tool returning the leg's
   own row (times, delays, BTS cause minutes, tail) from the same store, with
   no traversal. Arm B is `tailchain mcp --store bundles/demo.rl`.
5. **Score.** The last non-empty line of the final answer, stripped to letters,
   must equal the gold word.

## Reproduce

```bash
export PYTHONPATH=.
.venv/bin/python -m tailchain.agent_eval run     # 96 runs, needs the claude CLI
.venv/bin/python -m tailchain.agent_eval run --arms D --cap 10   # one arm
.venv/bin/python -m tailchain.agent_eval grade   # re-grades all four arms from saved transcripts, no key
```

The transcripts are in `results/agent_eval_runs/{A,B,C,D}/`, with session
"system" events stripped. `grade` reads only those and
`results/agent_eval_runs/sample.json`.

## Limits

- **n = 24**, one model (Sonnet), one run per leg per arm. With 11 of 11
  discordant pairs favouring arm B, the direction is clear, but the exact
  percentages are not tight: treat 54% as roughly "half" and 100% as "no
  misses in 24", not as a population rate.
- **The gold is a rule, not ground truth.** `bts-codes-v1` trusts BTS's cause
  codes. It says what the data supports, not what physically happened.
- **Arm C leaked.** The demo store holds 22,323 stored `Decision` nodes
  (TailChain's verdicts) that `get_schema` lists; all 24 arm C runs queried
  them. I found this after the first run and added arm D. C stays in the
  record as measured. The same store is what arm B's tools read, so B is also
  a relay of stored or computed verdicts.
- **Arm D is one run per flight, n = 24.** 18/24 against 13/24 for A is a
  direction, not a rate. D is still graded against a rule it never saw, and
  its answers may reflect a reasonable reading the rule does not take.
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
