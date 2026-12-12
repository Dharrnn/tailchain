# TailChain: blame follows the plane

[![CI](https://github.com/Dharrnn/tailchain/actions/workflows/ci.yml/badge.svg)](https://github.com/Dharrnn/tailchain/actions/workflows/ci.yml)

Your flight was late and the airline said "late aircraft". TailChain follows the plane back through a Relate graph
and tells you, or your AI agent, whose delay it really was.

**Judges start here (5 minutes):**

1. **See it:** open **[dharrnn.github.io/tailchain](https://dharrnn.github.io/tailchain/)** (Relate 1.6.0 WASM in
   your browser; no install, server or keys). The answer and its graph appear at once; the whole live graph is ready
   in 20-30 s on a first visit, and a return visit reopens it from the browser's storage.
2. **Run it:** `./judge.sh` (verifies Relate's signed release, installs it, passes three checks in 5-15 s), then
   `./tailchain.sh why OH5376 --date 2026-09-21`.
3. **Watch agents use it:** `claude --mcp-config demo/mcp.json`, or read the real runs in
   [`demo/agent-runs/`](demo/agent-runs/) and the Judgment Ledger in [`demo/ledger-runs/`](demo/ledger-runs/).
4. **Go deeper:** [`JUDGE.md`](JUDGE.md) walks through the commands with their real output;
   [`EVIDENCE.md`](EVIDENCE.md) maps every headline number to the command or file that reproduces it.

![Two flights, the same official reason, opposite answers](video/poster.png)

**Demo video (1:55):** https://youtu.be/xMwxKQWxHQ4 (also in the repo: [`video/tailchain-demo.mp4`](video/tailchain-demo.mp4)).

- **Status:** Live (Relate by Neo4j Hackathon 2026, theme "Context, connected")
- **Last reviewed:** 2026-12-12
- **Owner:** Dharrnn

## Use case

US airlines file 40.9% of their attributed delay minutes under one reason, **"late aircraft"** (September 2026, BTS
On-Time data: 3.70 M of 9.05 M minutes). That is a symptom, not a cause: the plane was late because an earlier flight
of the **same plane** was late, and that flight has its own record. The answer to "was it the airline?" lives in the
relationships between flights, so it is a graph question.

TailChain walks a late flight back along its aircraft to the flight where the delay began, reads that flight's own
BTS cause minutes, and gives one of three answers: **the airline's own delay** (`controllable`), **not the
airline's** (air traffic, weather or security: `not_controllable`), or **the data cannot tell** (`untraceable`).

**Who it is for:** travellers and the AI agents acting for them ("was it the airline's fault?"); journalists and
analysts auditing what "late aircraft" hides; airline schedulers looking at which turns pass delay on.

**What it found** in four real days (19-22 Sep 2026): of the **654,733 minutes** BTS filed as "late aircraft" on
9,068 flights, TailChain traces **24% back to the airline's own delays** and **36% to air traffic, weather or
security**; for 40% the data cannot tell. **182 delays of three hours or more** filed as "late aircraft" trace back to the airline's own delay
one or more flights earlier.

**Over all nine months (Jan-Sep 2026, 5,298,995 legs)**, built as one Relate graph per month with
`./tailchain.sh build --month 2026-01` (and so on): of the **34.9 M minutes** BTS filed as "late aircraft" on 512,727
flights, TailChain traces **29.4% back to the airline's own delays** and **30.4% to air traffic, weather or
security**; for 40.3% the data cannot tell. **10,819 delays of three hours or more** filed as "late aircraft" trace
back to the airline's own delay. Per month: [`results/month_findings.json`](results/month_findings.json), from
`python -m tailchain.month_findings`.

### Same official reason, opposite answers

```text
$ ./tailchain.sh why OH5376 --date 2026-09-21
decision: not_controllable (confidence high)
summary: OH5376 DCA→GRR arrived +140 min late; it started 3 flights back (8 h 51 min earlier, scheduled) on OH5626 RDU→DCA: an air-traffic (NAS) delay of 202 min, so it was not the airline's own delay (BTS: NAS).
root: 2026-09-21:OH:5626:RDU (NAS 202 min, 3 hops back)
  OH5376 DCA→GRR 2026-09-21 +140 min (BTS agrees)
  ← N613NN OH5501 ALB→DCA 2026-09-21 +168 late, 12 absorbed by turn, +156 passed on (BTS agrees)
  ← N613NN OH5501 DCA→ALB 2026-09-21 +193 late, +193 passed on (BTS agrees)
  ← N613NN OH5626 RDU→DCA 2026-09-21 +202 late, 16 absorbed by turn, +186 passed on (BTS agrees) [root: NAS delay at RDU]
verify: .venv/bin/python -m tailchain.cli why 2026-09-21:OH:5376:DCA --json
```

```text
$ ./tailchain.sh why DL1018 --date 2026-09-20
decision: controllable (confidence high)
summary: DL1018 FLL→RDU arrived +377 min late; it started 2 flights back (7 h 53 min earlier, scheduled) on DL1279 TPA→RDU: a carrier (airline) delay of 392 min, so it was the airline's own delay.
root: 2026-09-20:DL:1279:TPA (carrier 392 min, 2 hops back)
  DL1018 FLL→RDU 2026-09-20 +377 min (BTS agrees)
  ← N314NB DL1038 RDU→FLL 2026-09-20 +400 late, +400 passed on (BTS agrees)
  ← N314NB DL1279 TPA→RDU 2026-09-20 +409 late, +409 passed on (BTS agrees) [root: carrier delay at TPA]
verify: .venv/bin/python -m tailchain.cli why 2026-09-20:DL:1018:FLL --json
```

The connected context behind the first answer: an FAA ground stop at Washington National (ATCSCC advisory
`20260921-136`, 18:33-20:00Z, reason VOLUME) was **in force for 87 of the 206 minutes** OH5626 waited at Raleigh
(`WAITED_DURING {overlap_min: 87}`). TailChain says "in force while it waited", never "caused".

## How it uses Relate

- **Mode: single file.** The whole graph is one committed Relate 1.6.0 store, `bundles/demo.rl` (18 MB).
- **Why this mode:** one artefact to commit, hash and hand to every surface. The CLI, TailChain's MCP server,
  Relate's own MCP server and `judge.sh` all open the same file **read-only**, with no server to start, and the
  browser loads its export into **Relate WASM** in a worker. Agents that write get their **own** stores: a
  directory store per agent (`tailchain mcp --memory DIR`, written in transactions), and one flight's claim is
  exported as its own small `.rl` file (`tailchain claim`).
- **What the graph models:**

```mermaid
graph LR
  L1[":Leg OH5626<br/>RDU→DCA +202"] -- "NEXT_ON_TAIL {gap_min}" --> L2[":Leg OH5501<br/>DCA→ALB +193"]
  L2 -- NEXT_ON_TAIL --> L3[":Leg OH5501<br/>ALB→DCA +168"]
  L3 -- NEXT_ON_TAIL --> L4[":Leg OH5376<br/>DCA→GRR +140"]
  L1 -- "WAITED_DURING {overlap_min: 87}" --> A[":Advisory 136<br/>FAA ground stop, DCA"]
  L1 -- FLOWN_BY --> T[":Aircraft N613NN"]
  L1 -- "FROM / TO" --> P[":Airport RDU"]
  L1 -- DEP_WEATHER --> W[":WeatherHour RDU 18Z"]
  L4 -- "MARKETED_BY {flight: 5376}" --> C[":Carrier AA"]
  D[":Decision why:OH5376<br/>not_controllable"] -- ABOUT --> L4
  D -- ROOTED_AT --> L1
  D -- "CITES {overlap_min: 87}" --> A
```

| In `bundles/demo.rl` | Count |
|---|---|
| `:Leg` (every reported US flight leg, 19-22 Sep 2026, plus one dated 23 Sep) | 75,448 |
| `NEXT_ON_TAIL` (the same aircraft's next leg) | 67,072 |
| `:Aircraft`, `:Airport`, `:Carrier`, `:Bank` (hub connection waves) | 5,224 · 349 · 12 · 4,304 |
| `:Advisory` (FAA ground stops and delay programs), `UNDER_ADVISORY`, `WAITED_DURING` | 199 · 4,935 · 1,862 |
| `:WeatherHour` (hourly airport weather), `DEP_WEATHER`, `ARR_WEATHER` | 15,392 · 75,296 · 75,267 |
| `:Decision` (TailChain's own verdicts, derived), `ROOTED_AT`, `VIA`, `CITES` | 22,323 · 20,300 · 5,172 · 2,352 |
| Total | 123,278 nodes, 763,554 relationships |

**A judgment ledger.** TailChain stores its verdict for every late or cancelled leg as a derived `:Decision` node,
with `ROOTED_AT`, `VIA` and `CITES` edges to the evidence it rests on, plus the method and the SHA-256 of the
queries that produced it. Agents then ask the graph "has this happened before?" (`precedents`, a temporal multi-hop
query over those judgments):

```text
Decided before why:2026-09-21:OH:5376:DCA (not_controllable): 126 rooted at RDU (43 controllable, 83 not_controllable); 74 NAS at RDU (74 not_controllable); 17 citing FAA program 20260921-136 (17 not_controllable); 5 about N613NN's earlier flights (1 controllable, 3 not_controllable, 1 untraceable).
```

**Relate features used, and for what:**

| Relate feature | In TailChain |
|---|---|
| `.rl` single-file store, read-only opens | `bundles/demo.rl`, opened by the CLI, both MCP servers and `judge.sh` |
| Cypher, variable-length paths | the walk back along `NEXT_ON_TAIL` (`queries/why_late.cypher`) |
| Cypher 25 quantified path pattern | the same root as one statement with a per-hop slack test (`queries/why_root_qpp.cypher`); it agrees with the walk on 8,218 of the 8,699 Decisions rooted one or more flights back (the 481 others involve cancellations, which that statement does not cover: 419 are cancelled flights and 62 are rooted at a cancelled leg) |
| Point index, `point.distance` | `blast`: cancellations within a radius and the flights they reach 1-4 hops later |
| WASM in a worker | the page answers live in your browser and shows each query's PROFILE time |
| `classify`, statement timeout | the page's Cypher box runs only reads |
| Transactions | `record_decision` writes an agent's answer into its own store, all or nothing |
| `relate serve --mcp stdio --read-only` | Relate's own MCP (`read_cypher`, `get_schema`) on the same file, next to TailChain's tools |
| Full-text index + Cypher 25 `SEARCH` | `search`: FAA programs by words, then the flights that waited and the verdicts that cite them, one statement |
| Vector index + Cypher 25 `SEARCH` | `similar`: each Decision's 12-dimension delay fingerprint; the nearest cases, then their roots and verdicts, one statement |
| Explicit transactions, rollback | `whatif`: re-simulates the aircraft's later legs in a transaction, then rolls back (store verified unchanged) |
| Directory store, `--read-only=live` | `replay` writes a day commit by commit; `watch` follows it live and raises knock-on alerts |
| Ontology preview | `ontology apply`: 217 constraints on a copy; the far-end plan goes from 142,520 to 2 db hits |
| OPFS in the browser | the demo graph is kept in the tab's storage; Your trips is a private Relate store per traveller |
| `relate clone` | compacts the bundle after the build; turns one flight's claim into its own `.rl` file |
| Signed releases | `judge.sh` verifies the 1.6.0 release signature before installing anything |

### Relate 1.6.0 bugs we hit

Building TailChain ran into three Relate 1.6.0 bugs. Each reproduces today with a script in
[`docs/relate-issues/`](docs/relate-issues/); none is filed upstream yet, and we found no existing report.

1. **`relate extension check .` panics** (also `./`, `..`): exit 101 at `registry.rs:385`; an absolute path exits 2
   cleanly. [`cli/1_extension_check_panic.sh`](docs/relate-issues/cli/1_extension_check_panic.sh)
2. **The planner ignores the index `relate import` creates.** On 400k nodes the online `import_Leg_leg_id` RANGE index
   goes unused: a lookup by id scans (790,000 db hits, 272 ms); the same index behind a key constraint
   (`--graph-type`) seeks (2 db hits, 0.09 ms). [`perf/`](docs/relate-issues/perf/)
3. **WASM: an over-reported OPFS write kills the instance.** If `FileSystemSyncAccessHandle.write()` returns more than
   it was given, Relate panics at `opfs/slot.rs:138` and every later call, `free()` and a reopen fail. The page's
   `guardSyncWrites` turns it into a recoverable storage error. [`wasm/`](docs/relate-issues/wasm/)

The same folder records what we checked and ruled out: a writable open no longer rewrites a 1.6.0 store
([relatedb/relate#1567](https://github.com/relatedb/relate/issues/1567)), two creators get a clean "storage locked",
and read-only open time grows linearly with store size.

### Beyond the answer: ledger, what-if, search, backtest

- **The Judgment Ledger** (`tailchain ledger`, `tailchain mcp --ledger DIR`). 5,149 Decisions are flagged
  `needs_judgment`: TailChain's two rules disagree, or the data cannot tell. Agents adjudicate them in a shared
  Relate graph (a directory store cloned from the bundle): each takes a lease on an open Decision, then writes a
  `(:Judgment {by, verdict, confidence, rationale})-[:ON]->(:Decision)` with `CITES_LEG` edges to the legs it relied
  on, in one transaction; revisions are append-only (`SUPERSEDES`). In a real run, three Claude agents wrote 24
  Judgments on 12 open Decisions concurrently (48 commits; the two agents on each Decision agreed on 11 of 12; three
  runs of one model, so a consistency check, not independent proof). On AA2976 two agents overrode "untraceable"
  by citing BTS's 511 carrier minutes on the flight itself. The result is committed as `bundles/ledger-demo.rl`:
  `./tailchain.sh ledger show 2026-09-21:AA:2976:ORD --ledger bundles/ledger-demo.rl`. Transcripts:
  [`demo/ledger-runs/`](demo/ledger-runs/); summary: `results/ledger_summary.json`.
- **What-if in a rolled-back transaction** (`./tailchain.sh whatif OH5376 --date 2026-09-21`, MCP
  `what_if_on_time`): "If OH5626 RDU→DCA had left on time, N613NN's next 8 legs through 2026-09-22 would have
  arrived with 696 fewer delay minutes (4 late legs → 0), simulated in a Relate transaction and rolled back." The
  store is verified unchanged after the rollback, and a pure-Python reference agrees exactly.
- **Full-text `SEARCH`, then the graph** (`./tailchain.sh search thunderstorms chicago`, MCP `search_context`): one
  Cypher 25 statement finds the FAA programs, then walks to the flights that waited while each was in force and the
  verdicts that cite it (the O'Hare ground stop of 19 Sep: 60 flights waited, 179 Decisions cite it).
- **Read forward: a live replay** (`replay`, `watch`, MCP `knock_on_alerts`). `replay` writes one real day into a
  directory store commit by commit, as if live; `watch` follows that store with Relate's live read-only mode and flags
  flights that will inherit a delay, with how far ahead. On 21 Sep it flags the hero at 21:30Z:
  `OH5376 DCA→GRR sched 00:58Z +178 carried (3 h 28 min ahead)`. Over the whole day 83.5% of its late-inbound alerts
  were right, with a median warning of 193 minutes (`results/live_alert_quality.json`; one development day, scored
  after the fact). Run the replay, then follow it from a second terminal while it runs:

  ```bash
  ./tailchain.sh replay --day 2026-09-21 --from-store bundles/demo.rl --into stores/live/hero --start 2026-09-21T21:00 --end 2026-09-21T22:30 --speed 60
  ```

  ```bash
  ./tailchain.sh watch --live stores/live/hero --duration 120
  ```

  To reproduce the whole-day score (about 3 minutes), replay the full day and score it from a second terminal while it
  runs; it prints `late inbound 3729 legs, 83.5% right, median warning 193 min, 214 overdue`:

  ```bash
  ./tailchain.sh replay --day 2026-09-21 --from-store bundles/demo.rl --into stores/live/day --speed 600
  ```

  ```bash
  ./tailchain.sh watch --live stores/live/day --score --duration 400
  ```

- **On the page:** under every answer, the graph card (legs, aircraft, airports, hub bank, FAA program, the derived
  Decision and, where agents judged it, their Judgments), "Decided before" (TailChain's precedents), "Judged by agents"
  (the Judgment Ledger's verdicts, rationales and cited legs, e.g. AA2976 on 21 Sep), for an airline's own delay the
  commitments US DOT's dashboard lists for the airline that sold it (quoted, never "owed"), the forward panel and the hub-bank card ("35 departures it could
  not connect to at Washington and Philadelphia"), a blast-radius map and a 19-22 Sep event replay under "Under the
  hood", and **Your trips**: a private Relate store in your browser (OPFS) with Undo and a claim export. The demo graph
  is kept in OPFS, so a return visit opens it read-only without a download.
- **Delays like this one: vector search** (`./tailchain.sh similar OH5376 --date 2026-09-21`, MCP `similar_delays`).
  Each Decision carries a 12-dimension delay fingerprint (delay size, root-cause shares, hops back, turn slack, FAA
  program, cancellation, time of day; fixed scaling, no model) in a Relate vector index. One Cypher 25 statement finds
  the nearest cases, then walks to each one's root and verdict: OH5376's neighbours are air-traffic chains 3 flights
  back, DL1018's are the airline's own delays 2 flights back.
- **What the airline commits to.** For a delay traced to the airline itself, the agent's answer quotes what the US DOT
  Airline Customer Service Dashboard lists for the airline that sold the flight ("Commitments for Controllable
  Delays", page updated 10 Dec 2024; `data/dot_commitments.json`). DL1018 left 6 h 25 min late, past the dashboard's
  3-hour line for Delta's meal commitment. TailChain quotes the table; it never says what a passenger is owed.
- **All nine months, verified.** `./tailchain.sh fetch --months 2026-01..2026-09` downloads the BTS files (about
  550 MB) and checks each against `data/sources.lock.json`: all 18 match their pinned SHA-256s. Live sources whose
  snapshot has moved on since the lock (OurAirports, IEM) are reported as mismatches, never silently accepted.
  `PYTHONPATH=. .venv/bin/python -m tailchain.month_validation` then reproduces all 17 checked cells of the design's
  per-month table for every month (5,298,995 legs; [`docs/month-validation.md`](docs/month-validation.md)). The
  committed graph holds the demo days; the whole-month graphs build locally (`./tailchain.sh build --month 2026-01`,
  about 5 minutes and 90-117 MB each) and are not committed.
- **Is the carry rule right?** When it says an inbound aircraft passes 15+ minutes into the next flight, that flight
  leaves 15+ minutes late 93.4% of the time, against 58.0% for "the inbound was late" (F1 0.648 vs 0.584 over 66,435
  legs; descriptive, after the fact: [`docs/backtest.md`](docs/backtest.md)).

## Setup and run

You need macOS or Linux, Python 3.11+ and OpenSSH 8.1+ (for `ssh-keygen -Y verify`).

```bash
./judge.sh
```

`judge.sh` verifies the Relate 1.6.0 release signature against Neo4j's release key, checks every pinned hash,
installs `relate-db` 1.6.0 into `.venv` from hash-pinned wheels and the Relate CLI into `tools/relate`, then runs
three checks on the committed graph. It ends with `judge.sh: all checks PASS in <N>s` (5-15 s on a fresh clone, mostly the wheel install).

Ask your own questions with the wrapper (it runs `python -m tailchain.cli` from `.venv`):

```bash
./tailchain.sh why DL3161 --date 2026-09-21
```

```bash
./tailchain.sh precedents 2026-09-21:OH:5376:DCA
```

```bash
./tailchain.sh blast --airport PHL --from 2026-09-21T14:00:00 --to 2026-09-21T18:00:00
```

```bash
./tailchain.sh origins --airport ATL --date 2026-09-21
```

**The page** (Relate WASM in your browser, no backend). Serve the repository root on any free port:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8000/web/?flight=OH5376&date=2026-09-21`. If port 8000 is taken, use another, for example
8080. The answer paints at once from precomputed rows; the whole live graph is ready in 20-30 s on a first visit.

**Agents.** `demo/mcp.json` starts two MCP servers on the same file: `tailchain` (ten read-only domain tools:
`why_late`, `precedents`, `search_context`, `similar_delays`, `what_if_on_time`, `knock_on_alerts`, `blast_radius`,
`flight_lookup`, `origins_at`, `worst_root`) and `relate` (Relate's own `read_cypher` and `get_schema`). With `--memory DIR`, TailChain's server adds `record_decision`, which writes an
agent's answer into its own private Relate store, never the public data.

```bash
claude --mcp-config demo/mcp.json
```

**Does the graph make the agent more reliable? Measured.** On 24 late flights that BTS codes "late aircraft", Claude
Sonnet answered "was it the airline's own delay?" against the independent BTS-codes rule (`bts-codes-v1`), one run each:

| What the agent could see | Correct |
|---|---|
| The flight's own record only (what a flight-status API gives) | 13 / 24 |
| The raw Relate graph via Relate's own MCP (`read_cypher`), TailChain's stored verdicts removed | **18 / 24** (it walked `NEXT_ON_TAIL` itself in 23 of 24 runs) |
| The raw Relate graph with TailChain's `Decision` nodes in it | **24 / 24** (it found and cited the stored verdicts) |
| TailChain's MCP tools | 24 / 24 (relays the tool's verdict, which computes the rule) |

The links alone lift the agent from 13 to 18; the judgments stored in the graph take it to 24. n = 24, one model, $3.12
for all four arms. Method, limits and transcripts: [`docs/agent-eval.md`](docs/agent-eval.md); to re-grade from the
saved transcripts without a key, run `PYTHONPATH=. .venv/bin/python -m tailchain.agent_eval grade`.

Real, unedited Claude runs are in [`demo/agent-runs/`](demo/agent-runs/). To teach a coding agent this project,
copy the skill: `mkdir -p ~/.claude/skills && cp -r skills/tailchain ~/.claude/skills/`. Relate's own skill
installs with `tools/relate skill install`.

**Tests:**

```bash
PYTHONPATH=. .venv/bin/python -m unittest discover -s tests
```

```bash
npm test
```

The Python suite has 191 tests (about 3 minutes). The node suite has 93 (about 40 s; 92 run on a fresh clone, see below; no `npm install` needed: it uses the vendored WASM); it holds
the browser's answers to the Python answers field by field. One rail test needs the raw Digitraffic week and skips
without it.

**Rebuild the graph** from the public raw files (the downloads take a few minutes, the build about a minute):

```bash
./tailchain.sh build --month 2026-09 --demo
```

## Where the data lives

| Path | What |
|---|---|
| `bundles/demo.rl` | the graph: one Relate 1.6.0 single-file store, committed |
| `bundles/generic/finrail-2026-11-30.rl`, `bundles/generic/flights-demo.rl` | the generic engine's stores (Finnish trains; flights in the generic schema) |
| `web/data/demo.json.gz` | the same graph exported for the page, which loads it into Relate WASM |
| `web/data/ledger.json.gz` | the Judgment Ledger's 24 Judgments for the page (`web/export/export_ledger.py`) |
| `web/data/min_turn.json` | the minimum turn per carrier and airport, learned from 19,903 real turns |
| `data/derived/` | the FAA advisories and weather hours joined to the demo days |
| `queries/`, `web/queries/` | every Cypher statement, loaded by name by Python and the page ([index](queries/INDEX.md)) |

All data is real and public: BTS On-Time Reporting and Marketing Carrier files (September 2026), FAA ATCSCC
advisories, IEM hourly weather, OurAirports, mwgg time zones, FAA NASR, and Fintraffic Digitraffic for the rail
example. Licences and attributions: [`DATA_LICENSES.md`](DATA_LICENSES.md).

## How the answer is computed

- **The walk** (`tailchain/graph.py`, `queries/why_late.cypher`). For each earlier leg of the same aircraft: slack =
  scheduled turn minus the minimum turn for that carrier and airport; passed on = arrival delay minus the slack. The
  walk goes back while at least 15 minutes are passed on; the root is where it stops.
- **The verdict** (`tailchain/mcp.py`). The root's own BTS cause: carrier is the airline's; NAS, weather and security
  are not; anything else is "the data cannot tell". A second, stricter rule (`bts-codes-v1`, BTS codes only)
  cross-checks every answer, and `needs_judgment` flags any disagreement.
- **The same rule on Finnish trains** (`generic/`, `web/rail/`). Restated over a domain-free schema (`Job`,
  `Resource`, `Location`), it agrees with the flight walk on 75,448 of 75,448 legs and runs unchanged on a week of
  Finnish commuter trains (8,748 runs, 7,072 links) from Fintraffic's open API.

## Limits

- **Data as flown:** BTS has no crew, maintenance or gate data, and an aircraft swap breaks the chain. Cause codes
  are reported by the airlines. A root is TailChain's inference from BTS minutes and the scheduled rotation: BTS does
  not name roots, and "BTS agrees" is a consistency check with the airlines' codes, not proof.
- **Four days in the repo:** the committed graph covers 19-22 Sep 2026. The nine month graphs (about 1 GB) are built
  locally, not committed. They hold no FAA programs or weather (collected for the September demo days only), and
  each month is its own graph, so a delay carried from a month's last day into the next month is not followed.
- **Not in this build:** the FAA aircraft registry (its server refuses scripted downloads), so there is no same-model
  tail-swap what-if; and no delay forecast model, so the MCP server does not offer `at_risk`.
- **The data often cannot tell:** for 40% of the "late aircraft" minutes the trace ends at a leg BTS also codes late
  aircraft, or at a break in the aircraft's rotation. TailChain then says "the data cannot tell" instead of guessing.
- **A leg's own minutes do not root the walk while it carries 15+ late-aircraft minutes.** AA2976 (21 Sep) has 511
  carrier minutes of its own and is still `untraceable`. The summary names those minutes, and in the Judgment
  Ledger two agents overrode the verdict by citing them.
- **The live watcher's numbers need it running alongside `replay`.** 817 alerts and "3 h 28 min ahead" come from
  `watch` following a replay as it writes. Started on a finished replay, it sees later departures already in the
  store and reports 742 alerts. The page's forward card says 3 h 30 min: it counts from the inbound's stored
  departure (21:28Z), the watcher from the replay step that saw it (21:30Z).
- **Small evaluation:** the agent eval is 24 flights, one run each, one model (Claude Sonnet).
- **Two pinned sources changed upstream:** today's OurAirports and IEM September 2026 files no longer match
  `data/sources.lock.json`, so `fetch` refuses them until `--update-lock`. The committed graph is not affected.
- **First visit:** the page answers at once from precomputed rows; the whole live graph takes 20-30 s to load.

## Repository layout

| Path | Contents |
|---|---|
| `tailchain/` | build, graph walk, decisions, CLI, MCP server |
| `web/` | the static page; Relate WASM vendored in `web/vendor/relate-wasm/` |
| `generic/`, `web/rail/` | the domain-free engine and the Finnish rail page |
| `skills/tailchain/` | an agent skill for this project |
| `vendor/` | the signed Relate 1.6.0 release pins |
| `video/` | the demo film (HyperFrames source and the rendered MP4) |
| `docs/relate-issues/` | repro scripts for the Relate 1.6.0 bugs we hit |

## AI use

TailChain was built with significant AI assistance. Claude Code (Anthropic's Claude Opus, with Claude Sonnet for some
sub-tasks) wrote most of the code, tests, documentation and the demo video's source under Dharrnn's direction. The
video's voice is a local text-to-speech model (Kokoro). At runtime, Claude Sonnet is the agent in the agent
evaluation and the Judgment Ledger; the core walk, verdicts and page use no model.

TailChain's own code is MIT-licensed. Relate is Apache-2.0 (Neo4j).
