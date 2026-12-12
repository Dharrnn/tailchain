# Devpost submission text

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** Dharrnn

Paste each section into the matching Devpost field; "Does the graph help agents? Measured" goes at the end of
"What it does". Every number below is reproduced by the repository
(`./judge.sh`, the tests, `results/`).

## Project name

TailChain

## Tagline

Your flight was late and the airline said "late aircraft". TailChain follows the plane back through a Relate graph and
tells you, or your AI agent, whose delay it really was.

## Links

- **Live demo (no install):** https://dharrnn.github.io/tailchain/
- **Repository:** https://github.com/Dharrnn/tailchain
- **Demo video (1:55):** https://youtu.be/xMwxKQWxHQ4

## Inspiration

In September 2026, US airlines filed 40.9% of all attributed delay minutes under one reason: "late aircraft" (3.70 M of
9.05 M minutes, BTS On-Time data). That names a symptom, not a cause. The plane was late because an earlier flight of
the same plane was late, and that flight has its own record. "Was it the airline?" can only be answered by following
the relationships between flights: a graph question.

## What it does

TailChain loads every real BTS flight leg into a Relate graph and links each leg to the same aircraft's next leg
(`NEXT_ON_TAIL`). Ask about any flight, even by the number on your ticket, and it walks back along the aircraft to the
flight where the delay began, reads that flight's own BTS cause minutes, and answers: **the airline's own delay**,
**not the airline's** (air traffic, weather or security), or **the data cannot tell**, said plainly.

Same official reason, opposite answers:

- **OH5376** Washington → Grand Rapids, 21 Sep 2026, +140 min, officially "late aircraft". Traced back 3 flights to
  OH5626 Raleigh → Washington: an air-traffic delay of 202 min. **Not the airline.** An FAA ground stop at Washington
  was in force for 87 of the 206 minutes that flight waited.
- **DL1018** Fort Lauderdale → Raleigh, 20 Sep 2026, +377 min, also "late aircraft". Traced back 2 flights to DL1279
  Tampa → Raleigh: a carrier delay of 392 min. **The airline.** For an airline's own delay, TailChain quotes what that
  airline commits to on the US DOT Airline Customer Service Dashboard (for Delta: rebooking, a meal or meal voucher when
  the wait is 3 hours or more, hotel and transport for an overnight delay; DL1018 left 6 h 25 min late). It quotes the
  table; it never says what a passenger is owed.

Ask by the number on your ticket: AA5376 resolves through `MARKETED_BY` to the flight PSA Airlines operated as OH5376.

What it found in four real days (19-22 Sep 2026): of the 654,733 minutes BTS filed as "late aircraft", TailChain traces
24% back to the airline's own delays and 36% to air traffic, weather or security; for 40% the data cannot tell. 182
delays of three hours or more filed as "late aircraft" trace back to the airline's own delay.

Over all nine months (Jan-Sep 2026, 5,298,995 legs, one Relate graph per month): of 34.9 M "late aircraft" minutes on
512,727 flights, TailChain traces 29.4% back to the airline's own delays and 30.4% to air traffic, weather or
security; for 40.3% the data cannot tell. 10,819 delays of three hours or more filed as "late aircraft" trace back to
the airline's own delay.

## Does the graph help agents? Measured

On 24 late flights that BTS codes "late aircraft", scored against the independent BTS-codes rule (n = 24, one run each,
Claude Sonnet, $3.12 in total; transcripts re-grade without a key):

- with only the flight's own record (what a flight-status API gives): **13 / 24**;
- with only the raw Relate graph through Relate's own MCP (`read_cypher`) and TailChain's stored verdicts removed:
  **18 / 24**, the agent writing its own Cypher walk along `NEXT_ON_TAIL` in 23 of 24 runs;
- with the raw graph including TailChain's stored `Decision` nodes: **24 / 24**, the agent finding and citing them.

The links lift the agent from 13 to 18; the judgments stored in the graph take it to 24.

The carry rule behind every answer, checked against what happened: when it says an inbound aircraft passes 15+ minutes
into the next flight, that flight leaves 15+ minutes late 93.4% of the time, against 58.0% for "the inbound was late"
(66,435 legs; descriptive, after the fact).

## How it uses Relate

- **One single-file store**, `bundles/demo.rl` (18 MB, committed): 75,448 legs, 67,072 `NEXT_ON_TAIL`, aircraft,
  airports, hub banks, 199 FAA ground stops and delay programs, 15,392 weather hours and 22,323 `Decision` nodes:
  123,278 nodes and 763,554 relationships. The CLI, two MCP servers and `judge.sh` open it read-only; the browser loads
  its export into **Relate WASM**.
- **The graph does the reasoning:** a variable-length walk back along `NEXT_ON_TAIL`, the same root as one **Cypher 25
  quantified path pattern** with a per-hop slack test, and **full-text `SEARCH` then traversal** in one statement
  ("thunderstorms chicago" → the O'Hare ground stop → the 60 flights that waited → the 179 verdicts that cite it).
- **A judgment ledger:** TailChain stores its verdict on every late or cancelled leg as a derived `Decision` with
  `ROOTED_AT`, `VIA` and `CITES` edges to its evidence and the hash of the queries that produced it. Agents ask
  "has this happened before?" (`precedents`), and in the Judgment Ledger three Claude agents adjudicated open
  Decisions **concurrently in one shared Relate graph**, each write a transaction with a lease: 24 judgments, 48
  commits, the two agents on each Decision agreeing on 11 of 12, each Judgment citing the legs it relied on (three runs of one model: a consistency check, not independent proof). On AA2976 two agents overrode "untraceable" by citing BTS's 511 carrier minutes on the flight itself.
- **Full-text and vector `SEARCH`, then the graph:** "thunderstorms chicago" finds the O'Hare ground stop and walks to
  the 60 flights that waited and the 179 verdicts that cite it; "delays like this one" searches a vector index of
  12-dimension delay fingerprints on the Decisions (no model: fixed scaling of delay, cause shares, hops, slack, FAA
  program) and walks to each neighbour's root and verdict.
- **Reading forward, live:** `replay` writes a real day into a directory store commit by commit; `watch` follows it with
  Relate's `--read-only=live` and flags flights that will inherit a delay. It flags OH5376 3 h 28 min before departure;
  over the whole day 83.5% of its late-inbound alerts were right, median warning 193 minutes (one development day,
  scored after the fact).
- **What-if in a rolled-back transaction:** "If OH5626 had left on time, N613NN's next 8 legs would have arrived with
  696 fewer delay minutes (4 late legs → 0)", simulated in a Relate transaction and rolled back, the store verified
  unchanged.
- **Agents:** TailChain's MCP server (why_late, precedents, search_context, similar_delays, what_if_on_time,
  knock_on_alerts, blast_radius, origins_at, worst_root, flight_lookup) next to **Relate's own MCP server**
  (`read_cypher`, `get_schema`) on the same file; an agent skill; `relate skill install`.
- **In the browser:** Relate WASM in a worker holds the whole graph, kept in OPFS for return visits; every answer draws
  its graph (legs, aircraft, airports, hub bank, FAA program, the derived Decision and any agents' Judgments) from live
  queries; Your trips is a private Relate store per traveller in the tab; an ontology applies 217 constraints to a
  copy of the store.

## How we built it

- **Data, all real and public:** BTS On-Time Reporting and Marketing Carrier files, FAA ATCSCC advisories, IEM hourly
  weather, OurAirports, mwgg time zones, FAA NASR, and Fintraffic Digitraffic for a rail example.
- **Python (standard library + `relate-db` 1.6.0)** for the build, the walk, the CLI and the MCP server; **static ES
  modules** with vendored Relate WASM for the page (no build step); 83+ Cypher statements loaded by name by both.
- **Trust:** `./judge.sh` verifies the Relate 1.6.0 release signature against Neo4j's key, installs from hash-pinned
  wheels and passes its checks in 5-15 seconds on a fresh clone; CI runs it with 191 Python and 93 node tests,
  which hold the browser's answers to the Python answers word for word.
- **Every month verified:** all 18 BTS files for January-September match their pinned SHA-256s, and each month
  reproduces the design's per-month counts (5,298,995 legs); the committed graph holds the demo days.
- **Generality:** the same rule restated over a domain-free schema agrees with the flight walk on 75,448 of 75,448 legs
  and runs unchanged on a week of Finnish commuter trains.

## Challenges we ran into

Local clock times across time zones and midnight; deciding when delay is really passed on (learned minimum turns per
carrier and airport, from 19,903 real turns); and honesty: when an aircraft's previous leg does not connect, or the
inbound was on time, TailChain says the data cannot tell instead of guessing.

Known limitations, stated in the README too:

- **Four days in the repo.** The committed graph covers 19-22 Sep 2026; the nine month graphs build locally and hold
  no FAA programs or weather, and each month is its own graph.
- **The data often cannot tell.** For 40% of "late aircraft" minutes the trace ends at a leg BTS also codes late
  aircraft.
- **A flight's own minutes don't root the walk while it also carries 15+ late-aircraft minutes.** AA2976 has 511
  carrier minutes of its own and is still marked "cannot tell". The answer names those minutes, and the ledger's agents
  overrode the verdict.
- **The live watcher's 817 alerts need it running alongside the replay.** Started on a finished replay, it reports
  742.
- **A small eval.** It is 24 flights, one run each, one model.

## Accomplishments we're proud of

A traveller can paste a ticket number and get a sourced answer in a browser tab, an agent gets the same answer as a
tool, and both can cite earlier verdicts stored in the graph. Every number is reproducible from public data with one
command.

## What we learned

"Connected context" is not more data: the answer to "whose fault?" exists only in the links between records. An
embedded graph in one file is a product format: committed, hashed, opened read-only by a CLI and two MCP servers, and
loaded into a browser tab.

## What's next

More months (the parser reads any BTS month file), the aircraft registry for same-model tail-swap what-ifs, and a
forward view that warns travellers hours before departure when their aircraft is already running late.

## Built with

Relate (Neo4j) 1.6.0 · Cypher 25 · Relate WASM · Model Context Protocol · Claude · Python · JavaScript · BTS, FAA, IEM
and Fintraffic open data

## AI use

TailChain was built with significant AI assistance. Claude Code (Anthropic's Claude Opus, with Claude Sonnet for some
sub-tasks) wrote most of the code, tests, documentation and the demo video's source under Dharrnn's direction. The
video's voice is a local text-to-speech model (Kokoro). At runtime, Claude Sonnet is the agent in the agent
evaluation and the Judgment Ledger; the core walk, verdicts and page use no model.
