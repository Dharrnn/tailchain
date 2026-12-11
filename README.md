# TailChain: blame follows the plane

- **Status:** Live (hackathon submission, Relate by Neo4j Hackathon 2026, theme "Context, connected")
- **Last reviewed:** 2026-12-11
- **Owner:** Dharrnn

US airlines file 40.9% of their attributed delay minutes under one reason, **"late aircraft"**
(September 2026, BTS On-Time data: 3.70 M of 9.05 M minutes). "Late aircraft" names a symptom, not a
cause: the cause sits on an earlier flight of the same plane.

TailChain loads every real BTS flight leg into a **Relate** graph, links each leg to the same aircraft's
next leg (`NEXT_ON_TAIL`), walks a late flight back along its aircraft to the leg where the delay began,
and says whose delay it was: **the airline's own** (`controllable`), **not the airline's** (air traffic,
weather, security: `not_controllable`), or **the data cannot tell** (`untraceable`). The same graph runs
in the browser (Relate WASM), in a CLI, and as MCP tools for agents.

![TailChain demo](video/poster.png)

**Demo video:** `video/tailchain-demo.mp4` (1:45). **Try it:** `./judge.sh`, then open the page (below).

## Same official reason, opposite answers

Both flights below are coded by BTS as "late aircraft". Walking each aircraft back gives opposite answers.

```text
$ tailchain why OH5376 --date 2026-09-21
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
$ tailchain why DL1018 --date 2026-09-20
decision: controllable (confidence high)
summary: DL1018 FLL→RDU arrived +377 min late; it started 2 flights back (7 h 53 min earlier, scheduled) on DL1279 TPA→RDU: a carrier (airline) delay of 392 min, so it was the airline's own delay.
root: 2026-09-20:DL:1279:TPA (carrier 392 min, 2 hops back)
  DL1018 FLL→RDU 2026-09-20 +377 min (BTS agrees)
  ← N314NB DL1038 RDU→FLL 2026-09-20 +400 late, +400 passed on (BTS agrees)
  ← N314NB DL1279 TPA→RDU 2026-09-20 +409 late, +409 passed on (BTS agrees) [root: carrier delay at TPA]
verify: .venv/bin/python -m tailchain.cli why 2026-09-20:DL:1018:FLL --json
```

The connected context behind the first answer: an FAA ground stop at Washington National (ATCSCC advisory
`20260921-136`, 18:33-20:00Z, reason VOLUME) was **in force for 87 of the 206 minutes** OH5626 waited at
Raleigh (`WAITED_DURING {overlap_min: 87}`). TailChain says "in force while it waited", never "caused".

## Quick start

You need macOS or Linux, Python 3.11+ and OpenSSH 8.1+ (for `ssh-keygen -Y verify`).

```bash
./judge.sh
```

`judge.sh` verifies the Relate 1.6.0 release signature against Neo4j's release key, checks every pinned
hash, installs `relate-db` 1.6.0 into `.venv` from hash-pinned wheels, and runs three checks on the committed
demo graph. It ends with `judge.sh: all checks PASS in <N>s`.

Then ask your own questions:

```bash
PYTHONPATH=. .venv/bin/python -m tailchain.cli why DL3161 --date 2026-09-21
```

```bash
PYTHONPATH=. .venv/bin/python -m tailchain.cli blast --airport PHL --from 2026-09-21T14:00:00 --to 2026-09-21T18:00:00
```

```bash
PYTHONPATH=. .venv/bin/python -m tailchain.cli origins --airport ATL --date 2026-09-21
```

Open the page (Relate WASM in your browser, no backend):

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Then visit `http://127.0.0.1:8000/web/?flight=OH5376&date=2026-09-21`.

## Agents: the same walk as MCP tools

`tailchain mcp` is a stdio MCP server (stdlib Python) over the read-only demo graph. It offers six
read-only tools: `why_late`, `blast_radius`, `flight_lookup`, `origins_at`, `worst_root` and `precedents`.
With `--memory DIR` it adds `record_decision`, which writes an agent's answer into **its own** private Relate
store, never the public data.

```bash
claude --mcp-config demo/mcp.json
```

Two real, unedited Claude runs are in [`demo/agent-runs/`](demo/agent-runs/). In the
[OH5376 run](demo/agent-runs/oh5376.md) the agent calls `why_late`, then `precedents`. TailChain stores its
verdict for every late or cancelled leg as a derived `Decision` node, so the agent can answer "has this
happened before?" from the graph:

```text
Decided before why:2026-09-21:OH:5376:DCA (not_controllable): 126 rooted at RDU (43 controllable, 83 not_controllable); 74 NAS at RDU (74 not_controllable); 17 citing FAA program 20260921-136 (17 not_controllable); 5 about N613NN's earlier flights (1 controllable, 3 not_controllable, 1 untraceable).
```

## How it maps to the judging criteria

| Criterion | Where to see it |
|---|---|
| Effective use of connected context | `NEXT_ON_TAIL` walks (one Cypher query, `queries/why_late.cypher`); the same root as one Cypher 25 quantified path pattern (`queries/why_root_qpp.cypher`); FAA ground stops, weather hours and hub banks linked to every leg; `precedents` over 22,323 Decision nodes |
| AI and agentic capabilities | `tailchain mcp` (6 tools, typed schemas, `isError` results an agent can correct from); `record_decision` into an agent's own Relate store; the real Claude runs in `demo/agent-runs/` |
| Usefulness | same official reason, opposite answers; `blast` (what a closed airport's cancellations reach 1-4 flights later); `origins` (where an airport-day's late-aircraft minutes started) |
| Completeness | real data end to end (BTS, FAA ATCSCC, IEM weather, OurAirports); CLI, MCP server, browser page, the generic engine on Finnish trains; 80 Python tests and 36 node tests; `judge.sh` |
| Clarity | every answer comes with a `verify` command that reproduces it; every number on the page is computed by a query you can read |
| Creativity | the Relate graph runs in a browser tab; delay "blame" becomes a graph walk; the same rule runs unchanged on Finnish commuter trains (`generic/`, `web/rail/`) |

## How it works

```mermaid
flowchart LR
  BTS[BTS On-Time CSV<br/>Sept 2026] --> B[tailchain/build.py<br/>legs, NEXT_ON_TAIL]
  FAA[FAA ATCSCC<br/>ground stops] --> B
  WX[IEM hourly<br/>weather] --> B
  B --> RL[(bundles/demo.rl<br/>Relate 1.6.0 store)]
  RL --> D[decisions.py<br/>22,323 Decision nodes]
  D --> RL
  RL --> CLI[tailchain CLI]
  RL --> MCP[tailchain mcp<br/>agents]
  RL --> EXP[web/export<br/>demo.json.gz]
  EXP --> WASM[Relate WASM<br/>in a browser worker]
```

- **The walk** (`tailchain/graph.py`, `queries/why_late.cypher`). For each earlier leg of the same aircraft:
  slack = scheduled turn minus the minimum turn learned for that carrier and airport
  (`web/data/min_turn.json`, from 19,903 real turns); passed on = arrival delay minus the slack. The walk goes back
  while at least 15 minutes are passed on, and the root is where it stops.
- **The verdict** (`tailchain/mcp.py`, `decision_chain`). The root's own BTS cause: carrier is the
  airline's; NAS, weather and security are not; anything else is "the data cannot tell". A second, stricter rule
  (`bts-codes-v1`, BTS codes only) cross-checks every answer. When the two rules disagree, the answer says
  `needs_judgment`.
- **The graph** (`bundles/demo.rl`, 18 MB, one file). 75,448 real legs (19-23 Sep 2026), 67,072
  `NEXT_ON_TAIL`, 5,224 aircraft, 349 airports, 4,304 hub banks, 199 FAA advisories (4,935
  `UNDER_ADVISORY`, 1,862 `WAITED_DURING`), 15,392 weather hours, and 22,323 Decisions (8,341 the airline's,
  11,179 not the airline's, 2,803 cannot tell).
- **The queries** (`queries/`, `web/queries/`). 83 Cypher statements, loaded by name by Python and the page.
  Index: [`queries/INDEX.md`](queries/INDEX.md).

### The same rule on Finnish trains

`generic/` restates the walk over a domain-free schema (`Job`, `Resource`, `Location`,
`NEXT_ON_RESOURCE`). On the flights it agrees with TailChain's own walk on 75,448 of 75,448 legs
(`python -m generic.flights parity`). Pointed at a week of Finnish commuter trains from Fintraffic's open
Digitraffic API (2026-11-30..12-06, 8,748 train runs, 7,072 links), the same three Cypher statements answer:

```text
Z 9864 LH→HKI (2026-12-04:9864:LH): controllable; root 2026-12-04:9863:HKI 1 job(s) back by rule 'walk', cause K2 (Kalustovika, controllable, 25 min)
  Z 9864 LH→HKI 24 <- Z 9863 HKI→LH 30
```

`web/rail/` runs those statements in Relate WASM on the live Digitraffic feed. Source: Fintraffic /
digitraffic.fi, CC BY 4.0.

Rebuild the graph from the raw public files (about a minute after the downloads):

```bash
PYTHONPATH=. .venv/bin/python -m tailchain.cli build --month 2026-09 --demo
```

## Data

All real, all public. Licences and attributions: [`DATA_LICENSES.md`](DATA_LICENSES.md).

| Source | Used for |
|---|---|
| BTS On-Time Reporting and Marketing Carrier files, Sept 2026 | every leg, its delays and BTS cause minutes; codeshare marketing carrier |
| FAA ATCSCC advisories (fly.faa.gov) | ground stops and ground delay programs |
| IEM ASOS archive | hourly airport weather |
| OurAirports, mwgg/Airports, FAA NASR | airport names, coordinates, time zones, ARTCC |
| Fintraffic Digitraffic (CC BY 4.0) | the Finnish rail example |

## What this build does not include

- **The FAA aircraft registry.** The registry server refuses scripted downloads. Without it, aircraft carry only
  their tail number, and the tail-swap what-if has no same-model candidates, so it is not shipped.
- **The at-risk forecast model and the nine-month studies.** The design these files implement also describes
  a trained delay forecast and pre-registered studies over January-September 2026. They are not part of this build,
  and no number from them appears here. The `at_risk` MCP tool is therefore not offered.
- **Limits of the data.** BTS legs are as flown: there is no crew, maintenance or gate data, and a tail swap breaks
  the chain. Cause codes are reported by the airlines. "BTS agrees" is a consistency check with those codes, not
  proof. A root is an inference from BTS minutes and the scheduled rotation; BTS does not name roots.

## Repository layout

| Path | Contents |
|---|---|
| `tailchain/` | build, graph walk, decisions, CLI, MCP server |
| `queries/`, `web/queries/` | the Cypher statements |
| `web/` | the static page; Relate WASM vendored in `web/vendor/relate-wasm/` |
| `generic/`, `web/rail/` | the domain-free engine and the Finnish rail page |
| `bundles/demo.rl` | the committed demo graph |
| `vendor/` | the signed Relate 1.6.0 release pins |
| `tests/` | Python and node tests |
| `replicate/` | the design specification this code implements |

## Tests

```bash
PYTHONPATH=. .venv/bin/python -m unittest discover -s tests
```

```bash
node --test tests/web/*.test.mjs
```

The Python suite has 80 tests and the node suite 36 (the browser's decision logic is held to the Python
answers field by field, plus the rail engine).

TailChain's own code is MIT-licensed. Relate is Apache-2.0 (Neo4j).
