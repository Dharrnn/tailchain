# TailChain evidence

<!-- Type: Reference -->

- **Status:** Live
- **Last reviewed:** 2026-12-12
- **Owner:** Dharrnn

Each headline number in `README.md` and `SUBMISSION.md`, the command or committed file that reproduces it, and what a check on 2026-12-12 found.

Store counts are read-only Cypher on `bundles/demo.rl`, run like this:

```bash
PYTHONPATH=. .venv/bin/python -c "from tailchain.graph import open_store, run_text; db = open_store('bundles/demo.rl'); print(run_text(db, 'MATCH (n) RETURN count(n) AS nodes')); db.close()"
```

## Use case and findings

| Claim | Value | Reproduce with | Checked |
|---|---|---|---|
| Share of September 2026 attributed delay minutes coded "late aircraft" | 40.9% (3.70 M of 9.05 M) | Sum the five `*Delay` cause columns of `data/raw/bts/2026-09.zip` (fetched by `./tailchain.sh fetch --months 2026-09`) | re-run 2026-12-12: 3,704,350 of 9,049,824 = 40.93%; the zip's SHA-256 matches `data/sources.lock.json` |
| Late-aircraft minutes in the demo days | 654,733 min on 9,068 flights | `MATCH (l:Leg) WHERE NOT l.cancelled AND l.late_aircraft_min >= 15 RETURN count(l), sum(l.late_aircraft_min)` (the `queries/origins_population.cypher` filter over every airport and day) | re-run 2026-12-12 |
| Shares of those minutes by verdict | 24% controllable, 36% not controllable, 40% untraceable | Same population joined to `(d:Decision)-[:ABOUT]->(l)`, grouped by `d.verdict` | re-run 2026-12-12: 156,793 / 236,866 / 261,074 min = 23.9% / 36.2% / 39.9% |
| Three-hour delays filed as "late aircraft" traced to the airline's own delay | 182 | `MATCH (d:Decision {verdict:'controllable'})-[:ABOUT]->(l:Leg) WHERE d.hops >= 1 AND l.arr_delay >= 180 AND l.late_aircraft_min >= 15 RETURN count(l)` | re-run 2026-12-12: 182. Corrected the same day from 203, which counted 21 legs with under 15 late-aircraft minutes |
| Nine months, late-aircraft minutes | 34,911,750 min on 512,727 flights; 29.4% / 30.4% / 40.3% | `./tailchain.sh build --month 2026-01` … `2026-09`, then `python -m tailchain.month_findings` → `results/month_findings.json` | built and run 2026-12-12 (about 5 min a month, 80 s for the findings) |
| Nine months, three-hour delays traced to the airline's own delay | 10,819 | same, `three_hour_controllable` | built and run 2026-12-12 |
| Demo date range | four real days, 19-22 Sep 2026 | `MATCH (l:Leg) RETURN l.date, count(*)`; `tailchain/demo.py` `DEMO_DATES` | re-run 2026-12-12: 16,938 / 20,517 / 20,119 / 17,873 legs for 19-22 Sep, plus 1 leg dated 23 Sep. Corrected the same day from "five days (19-23 Sep)" |
| OH5376 answer | not_controllable, root OH5626 3 hops back, NAS 202 min | `./tailchain.sh why OH5376 --date 2026-09-21` | re-run 2026-12-12: output matches the README block |
| DL1018 answer | controllable, root DL1279 2 hops back, carrier 392 min | `./tailchain.sh why DL1018 --date 2026-09-20` | re-run 2026-12-12 |
| DL1018 wait | 6 h 25 min late | `MATCH (l:Leg {id: '2026-09-20:DL:1018:FLL'}) RETURN l.dep_delay` | re-run 2026-12-12: 385 min |
| FAA ground stop overlap on OH5626 | 87 of 206 min, advisory `20260921-136` | `MATCH (:Leg {id: '2026-09-21:OH:5626:RDU'})-[w:WAITED_DURING]->(a) RETURN w.overlap_min, a.id` | re-run 2026-12-12: 87, dep_delay 206, `20260921-136` |

## Graph contents (`bundles/demo.rl`)

| Claim | Value | Reproduce with | Checked |
|---|---|---|---|
| `:Leg` | 75,448 | `MATCH (n) RETURN labels(n)[0], count(*)` | re-run 2026-12-12 |
| `NEXT_ON_TAIL` | 67,072 | `MATCH ()-[r]->() RETURN type(r), count(*)` | re-run 2026-12-12 |
| `:Aircraft`, `:Airport`, `:Carrier`, `:Bank` | 5,224 / 349 / 12 / 4,304 | label counts | re-run 2026-12-12 |
| `:Advisory`, `UNDER_ADVISORY`, `WAITED_DURING` | 199 / 4,935 / 1,862 | label and type counts | re-run 2026-12-12 |
| `:WeatherHour`, `DEP_WEATHER`, `ARR_WEATHER` | 15,392 / 75,296 / 75,267 | label and type counts | re-run 2026-12-12 |
| `:Decision`, `ROOTED_AT`, `VIA`, `CITES` | 22,323 / 20,300 / 5,172 / 2,352 | label and type counts | re-run 2026-12-12 |
| Totals | 123,278 nodes, 763,554 relationships | `MATCH (n) RETURN count(n)`; `MATCH ()-[r]->() RETURN count(r)` | re-run 2026-12-12 |
| Decisions flagged `needs_judgment` | 5,149 | `MATCH (d:Decision) WHERE d.needs_judgment = true RETURN count(d)` | re-run 2026-12-12 |
| QPP agrees with the walk | 8,218 of 8,699; the 481 others involve cancellations (419 cancelled, 62 rooted at a cancelled leg) | `MATCH (d:Decision)-[:ABOUT]->(l) WHERE d.hops >= 1 RETURN d.qpp_agrees, l.cancelled, count(*)` | re-run 2026-12-12. Wording corrected the same day from "all 481 others are cancelled flights" |
| Precedents line for OH5376 | 126 / 74 / 17 / 5 | `./tailchain.sh precedents 2026-09-21:OH:5376:DCA` | re-run 2026-12-12: text identical |
| Minimum turns learned from | 19,903 turns | `web/data/min_turn.json` field `pairs` | read from `web/data/min_turn.json` |
| Store file size | 18 MB | `ls -l bundles/demo.rl` | re-run 2026-12-12: 19,165,184 bytes (18.3 MiB) |
| Delay fingerprint dimensions | 12 per Decision | `MATCH (d:Decision) RETURN size(d.fp), count(*)` | re-run 2026-12-12: 12 on all 22,323 |
| Cypher statements | 83+ | `ls queries/*.cypher web/queries/*.cypher \| wc -l` | re-run 2026-12-12: 95 files |

## Agent evaluation

| Claim | Value | Reproduce with | Checked |
|---|---|---|---|
| Flight record only | 13 / 24 | `PYTHONPATH=. .venv/bin/python -m tailchain.agent_eval grade` | from committed artefact, not re-run: `results/agent_eval_before_after.json` (arm A) |
| Raw graph, stored verdicts removed | 18 / 24, walked `NEXT_ON_TAIL` in 23 of 24 | same | from committed artefact, not re-run: `results/agent_eval_before_after.json` (arm D, `traversal.walked_next_on_tail` 23) |
| Raw graph with stored Decisions | 24 / 24 | same | from committed artefact, not re-run: `results/agent_eval_before_after.json` (arm C) |
| TailChain MCP tools | 24 / 24 | same | from committed artefact, not re-run: `results/agent_eval_before_after.json` (arm B) |
| Cost of all four arms | $3.12 | same | from committed artefact, not re-run: `results/agent_eval_before_after.json` (`total_cost_usd`; 0.32 + 0.59 + 0.98 + 1.23) |

## Judgment Ledger

| Claim | Value | Reproduce with | Checked |
|---|---|---|---|
| Judgments, Decisions judged, agents | 24 on 12, three agents | `MATCH (j:Judgment)-[:ON]->(d:Decision) RETURN count(j), count(DISTINCT d), count(DISTINCT j.by)` on `bundles/ledger-demo.rl` | re-run 2026-12-12: 24, 12, 3 |
| Commits | 48 | `results/ledger_summary.json` `commits` | read from `results/ledger_summary.json` |
| Agents agreeing per Decision | 11 of 12 | `results/ledger_summary.json` `between_agents` | read from `results/ledger_summary.json` |
| AA2976's own carrier minutes | 511 | `MATCH (l:Leg {id: '2026-09-21:AA:2976:ORD'}) RETURN l.carrier_min` | re-run 2026-12-12 |
| AA2976 overridden by two agents | 2 × controllable | `./tailchain.sh ledger show 2026-09-21:AA:2976:ORD --ledger bundles/ledger-demo.rl` | re-run 2026-12-12 (Cypher on the same store): agent-a and agent-b, both controllable |

## What-if, search and backtest

| Claim | Value | Reproduce with | Checked |
|---|---|---|---|
| What-if for OH5626 | 8 legs, 696 fewer minutes, 4 late legs → 0 | `./tailchain.sh whatif OH5376 --date 2026-09-21` | re-run 2026-12-12: text identical |
| O'Hare ground stop of 19 Sep | 60 flights waited, 179 Decisions cite it | `./tailchain.sh search thunderstorms chicago` | re-run 2026-12-12: program `20260919-020`. Two other O'Hare stops that day match too (123 / 340 and 87 / 234) |
| Carry rule precision vs naive | 93.4% vs 58.0%, F1 0.648 vs 0.584, 66,435 legs | `docs/backtest.md` | read from `results/backtest.json` (0.9335 / 0.5803, F1 0.6478 / 0.5842) |

## Live replay and watcher

| Claim | Value | Reproduce with | Checked |
|---|---|---|---|
| Whole-day late-inbound score | 3,729 legs, 83.5% right, median warning 193 min, 214 overdue | `replay --day 2026-09-21 ... --into stores/live/day` plus `watch --live stores/live/day --score` (about 3 min) | from committed artefact, not re-run: `results/live_alert_quality.json` |
| Hero alert lead time | 3 h 28 min | same, or the quick hero run | from committed artefact, not re-run: `results/live_alert_quality.json` `alert_list` (the `[21:30Z]` line) |
| Quick hero run alerts | 817 | `replay ... --start 2026-09-21T21:00 --end 2026-09-21T22:30` plus `watch --live stores/live/hero` | NOT CHECKED: no committed artefact, replay not run. The value matches the acceptance spec `design notes 15-acceptance.md` |
| Watcher on a finished replay | 742 | `watch` on a completed hero store | NOT CHECKED: no committed artefact or spec line found |

## Scale, generality and tests

| Claim | Value | Reproduce with | Checked |
|---|---|---|---|
| Legs January-September | 5,298,995 | `PYTHONPATH=. .venv/bin/python -m tailchain.month_validation` | from committed artefact, not re-run: `results/month_validation.json` (`totals`; 17 cells ok for each of 9 months) |
| BTS files matching pinned SHA-256 | 18 of 18 | `./tailchain.sh fetch --months 2026-01..2026-09` | re-run 2026-12-12 on the local copies: SHA-256 of all 9 `data/raw/bts/` and 9 `data/raw/mkt/` zips match `data/sources.lock.json` (no download) |
| Generic engine parity | 75,448 / 75,448 | `generic/` engine | read from `generic/results/flights-parity.json` (`agree` 75,448, no mismatches) |
| Finnish rail week | 8,748 runs, 7,072 links | `generic/` engine | read from `generic/results/finrail-2026-11-30.json` |
| Ontology | 217 constraints; far-end plan 142,520 → 2 db hits | `./tailchain.sh ontology apply` | from committed artefact, not re-run: `tests/test_ontology.py` assertions |
| Python tests | 191 | `PYTHONPATH=. .venv/bin/python -m unittest discover -s tests` | re-run 2026-12-12: `Ran 191 tests`, OK |
| Node tests | 93 | `npm test` | from committed artefact, not re-run: 90 `test(` calls in `tests/web/` plus 3 from loops (3 widths, 2 flights) = 93 |
