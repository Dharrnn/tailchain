# Devpost submission text

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** Dharrnn

Paste each section into the matching Devpost field.

## Project name

TailChain

## Tagline

Blame follows the plane: walk a late flight back along its aircraft in a Relate graph, and find out whose delay
it really was.

## Inspiration

When a US flight is late, the airline files a reason with the Bureau of Transportation Statistics. In September
2026, 40.9% of all attributed delay minutes went under one reason: "late aircraft" (3.70 M of 9.05 M minutes).
That is a symptom, not a cause. The plane was late because an earlier flight of the same plane was late, and that
earlier flight has its own record. The answer to "was it the airline?" is hidden in the connections between
flights, which makes it a graph question.

## What it does

TailChain loads every real BTS flight leg into a Relate graph and links each leg to the same aircraft's next leg
(`NEXT_ON_TAIL`). Ask about any flight, and it walks back along the aircraft to the flight where the delay began,
reads that flight's own BTS cause minutes, and gives one of three answers:

- **the airline's own delay** (a carrier delay, or a carrier cancellation);
- **not the airline's** (air traffic control, weather or security);
- **the data cannot tell**, said plainly and never dressed up as either answer.

Two flights with the same official reason, "late aircraft", get opposite answers:

- **OH5376** Washington → Grand Rapids, 21 Sep 2026, +140 min. Traced back 3 flights to OH5626 Raleigh →
  Washington: an air-traffic (NAS) delay of 202 min. **Not the airline.** An FAA ground stop at Washington was
  in force for 87 of the 206 minutes that flight waited.
- **DL1018** Fort Lauderdale → Raleigh, 20 Sep 2026, +377 min. Traced back 2 flights to DL1279 Tampa → Raleigh:
  a carrier delay of 392 min. **The airline.**

Every answer shows the chain (minutes absorbed by each turn and passed on), checks each hop against BTS's own
codes, cross-checks the root with a second rule, and ends with a command that reproduces it.

It runs in three places from one Relate graph:

- **In the browser:** Relate 1.6.0 WASM in a worker loads the whole demo graph (75,448 legs) and answers live,
  showing the Cypher and the PROFILE timings measured in your tab. No server.
- **For agents:** `tailchain mcp`, an MCP server with six read-only tools (`why_late`, `blast_radius`,
  `flight_lookup`, `origins_at`, `worst_root`, `precedents`) and an opt-in `record_decision` that writes into
  the agent's own private Relate store.
- **On the command line:** `tailchain why OH5376 --date 2026-09-21`, `blast`, `origins`, `precedents`, `claim`.

TailChain also stores its own verdict for each of the 22,323 late or cancelled legs as a `Decision` node, so an
agent can ask "has this happened before?". For OH5376, a real Claude run used `precedents` and found 126
earlier cases traced back to Raleigh, 74 of them air-traffic delays at Raleigh (all not the airline's), and 17
citing the same FAA ground stop.

## How we built it

- **Data:** BTS On-Time Reporting and Marketing Carrier files (September 2026), FAA ATCSCC ground-stop and
  ground-delay advisories, IEM hourly airport weather, OurAirports, mwgg time zones and FAA NASR. All public, all
  real, every count checked.
- **Graph:** one Relate `.rl` file (18 MB) with legs, airports, aircraft, carriers, hub banks, weather hours, FAA
  advisories and Decisions: 123,278 nodes and 763,554 relationships of 24 types.
- **Logic:** the walk is one Cypher query back along `NEXT_ON_TAIL`. The slack at each turn uses a minimum turn
  learned per carrier and airport from 19,903 real turns. The same root is also computed as a single Cypher 25
  quantified path pattern, and on 21 September it agrees with the walk on every own-delay root.
- **Trust:** the Relate 1.6.0 release is signature-verified against Neo4j's release key before anything is
  installed. `./judge.sh` runs the whole check in about 10 seconds on a fresh clone. 80 Python tests and 36 node
  tests hold the browser to the Python answers.
- **Generality:** the same three Cypher statements, over a domain-free schema (`Job`, `Resource`,
  `Location`), run unchanged on a week of Finnish commuter trains from Fintraffic's open API.

## Challenges we ran into

Time zones and midnight crossings: BTS gives local clock times, so every leg is converted to UTC per airport with
DST, choosing the actual departure nearest to schedule plus delay. Deciding when delay is really passed on: a long
turn absorbs it, so the walk uses learned minimum turns, not a flat number. Being honest about "cannot tell":
when the inbound flight was on time or the chain breaks, TailChain says so instead of guessing.

## Accomplishments we're proud of

Every number reproduces from public data. The demo graph's counts, the learned turn table and the hero answers
match the design spec exactly. A real Claude agent answers a traveller's question through the MCP tools and cites
earlier decisions from the graph. The same Relate graph answers identically in a browser tab, a CLI and an MCP
server.

## What we learned

An embedded graph that fits in one file changes how you ship data products: the same artefact is committed,
hashed, opened read-only by a CLI and an MCP server, and loaded into a browser tab. "Connected context" is not
just more data: the answer to "whose fault?" only exists in the links between records.

## What's next

More months (the parser and linker already read any BTS month file; the build command makes the September demo
bundle today), the aircraft registry for same-model tail-swap
what-ifs, and a forward view that flags a flight hours before departure when its aircraft is already running
late.

## Built with

Relate (Neo4j) 1.6.0: embedded graph store, Cypher 25, WASM, Python binding, CLI · Python (standard library) ·
JavaScript (ES modules, no build step) · Model Context Protocol · Claude · BTS, FAA, IEM and Fintraffic open data

## Links

- **Repository:** https://github.com/Dharrnn/tailchain
- **Demo video:** add the YouTube or Vimeo link after uploading `video/tailchain-demo.mp4`
