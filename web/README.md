# TailChain web page

<!-- Type: How-to -->

- **Status:** Live
- **Last reviewed:** 2026-12-12
- **Owner:** TailChain builders

The static page that answers "Why was my flight late?" live in your browser: Relate 1.6.0 WASM runs in a
dedicated worker, loads `data/demo.json.gz`, runs the same `.cypher` files as the Python CLI, and
`lib/decision.mjs` applies the same rule as `tailchain/mcp.py` to the rows.

## Serve it

Serve the **repository root**, not `web/`: the page reads the shared statements from `../queries/`.

```bash
cd /path/to/tailchain
python3 -m http.server 8000
```

Then open `http://localhost:8000/web/`. Deep links: `?flight=DL1018&date=2026-09-20`,
`?flight=AA5376&date=2026-09-21` (a codeshare ticket number, resolved by `MARKETED_BY`),
`?leg=2026-09-21:OH:5376:DCA`, `?flight=AA2976&date=2026-09-21` (two agents overrode TailChain), `&graph=1` (opens the graph), `#trips` (Your trips), `#hood` (Under the hood). No build step, no
npm at run time, no COOP/COEP headers needed.

## Files

| Path | What it does |
|---|---|
| `index.html`, `first.css` | the page and its V1 design tokens (`09` §1) |
| `app.js` | boot, the worker client, lookup, answer, Back panel, Cypher sheet, Cypher box |
| `ctxgraph.mjs` | the graph card under the answer's headline: the walk and what the store links to it, as SVG |
| `graph.mjs` | "See it as a graph": the deciding path as an SVG graph |
| `worker.js` | the Relate store: phased load, per-query readiness, query, PROFILE, classify, read-only box |
| `lib/engine.mjs` | schema, bulk loaders (`08` §4, verbatim), the phase plan, REACH |
| `lib/decision.mjs` | `attribute`, `bts_rule_root`, `decision_chain` ported from the Python reference |
| `lib/answer.mjs` | the page's words (`09` §3.3-§3.9) |
| `lib/gather.mjs` | the fixed list of queries one answer reads, the graph card's and "Decided before"'s |
| `lib/context.mjs` | the graph card's model and layout, "Decided before" (`precedent_groups` ported), the codeshare note, "What this means for you" |
| `queries/context.cypher` | the graph card's relationships, one row per relationship of each shown leg |
| `lib/ledger.mjs` | "Judged by agents" and Under the hood's ledger summary: the override line, the cited legs, the summary's lines |
| `queries/judgments.cypher` | the agents' Judgments `ON` one leg's Decision, the legs each `CITES_LEG`, TailChain's own verdict |
| `queries/ledger.cypher` | the ledger counted live: Judgments, Decisions, unanimous, overrides, agents, models, commits |
| `export/export_ledger.py` | writes `data/ledger.json.gz` from `bundles/ledger-demo.rl` (read-only) and `results/ledger_summary.json` |
| `lib/commitments.mjs` | US DOT's "Commitments for Controllable Delays" quoted under a controllable answer (`tailchain/commitments.py` ported) |
| `lib/cypher.mjs` | the read-only box's guard and the PROFILE helpers (`08` §7) |
| `export/precompute_first.mjs` | writes `data/first.json`, the first paint's rows |
| `lib/opfs-store.mjs` | keeping a store in browser storage (OPFS): the store's name, the completion marker, read-only sharing, the `write()` guard, starting the build worker from the page (`runBuild`), what the page says when the graph is not kept |
| `trips.mjs`, `trips.css` | Your trips: "Add to my trips" under an answer, the list with each flight's verdict, Undo, the claim file, "Clear all my data" |
| `trips-worker.js` | the private store `opfs://tailchain-trips` (in memory without OPFS), one message at a time |
| `lib/tripstore.mjs` | the private store's operations, each write one transaction: add, undo, list, export (`03` §6) |
| `lib/claim.mjs` | one flight's subgraph as the claim JSON (with its Cypher), and the printable summary built from it |
| `forward.mjs`, `next.css` | "What happens next?" under an answer: the plane's next flights, the connections it made impossible at the hub, links to the map tools (`09` §3.5-§3.6) |
| `lib/next.mjs` | the carry rule forward from the root, the bank sums and the cards' words |
| `map.mjs` | Under the hood's blast radius and event replay, drawn as SVG (`09` §6.6) |
| `lib/model.mjs` | the replay's point-in-time rule and knock-on, the Albers projection, the blast tallies in the CLI's order, the greedy labels |
| `lib/usmap.mjs` | a coarse hand-traced outline of the contiguous US and the Great Lakes, drawn faint behind the maps; no external data |
| `vendor/relate-wasm/` | `@relate/relate-wasm` 1.6.0, vendored |

## The Judgment Ledger on the page

`data/ledger.json.gz` holds the 24 Judgments of the committed ledger (`bundles/ledger-demo.rl`), their 62 `CITES_LEG`
edges, the `SUPERSEDES` edges (none yet) and the ledger's `Meta` node, with `results/ledger_summary.json`'s headline
numbers. The worker loads them after the Decisions, as `(:Judgment)-[:ON]->(:Decision)` and
`(:Judgment)-[:CITES_LEG {role}]->(:Leg)`, in the same build that is kept in OPFS (store version 7), so a return
visit reads them from the read-only store. An answer whose Decision has Judgments shows "Judged by agents"
(`judgments.cypher`): each agent's verdict, confidence, rationale and cited legs (each opens that leg), and a line
such as "TailChain decided can't tell (untraceable); two agents overrode it". The graph card draws them dashed, with
`CITES_LEG` only to the legs it shows. Under the hood counts the ledger live (`ledger.cypher`). If the file does not
download, the page answers without it and keeps nothing in storage. After the ledger changes, run this, then
`node web/export/precompute_first.mjs`, and bump `STORE_VERSION` in `lib/engine.mjs`:

```bash
.venv/bin/python web/export/export_ledger.py
```

## Where the graph lives

The first visit downloads `data/demo.json.gz` and loads it in memory in phases. Once the whole graph is in,
the worker asks the page for a build worker (`worker.js` again, started by `app.js`: a worker started from inside a
worker never loads in some browsers, such as the Claude desktop pane on `http://127.0.0.1`), which writes it to
`opfs://tailchain-demo-<loader>-<12 hex of the demo version>` from the same downloaded bytes, in one transaction, then writes `(:Meta {key: 'demo', complete: true})` in its own.
A return visit, or a second tab, opens that store read-only and downloads nothing. A store with no marker, or
another version, is rebuilt, and older versions are deleted. If the browser refuses the store (full, a private
window, no OPFS), the tab keeps the graph in memory and the load line says so.

Measured with Playwright 1.65 and headless Chromium 1255 on 127.0.0.1, with a fresh profile, on 2026-12-11:

| Visit | The story's day live | Whole graph live | Download |
|---|---|---|---|
| First | 2.7-3.1 s | 19.7-21.4 s, then kept about 17.5 s later | 5.4 MB |
| Return, or a second tab | 3.8-4.7 s | 3.8-4.7 s | none |

## Your trips and the claim file

"Add to my trips" writes, in one transaction, the flight's `LegRef` into a `Trip` and its
`Decision {id: 'why:<leg>@me'}`. The Decision is `ABOUT`, `ROOTED_AT` and `CHAIN {hops}` to every leg the walk
read, with BTS's minutes, and `CITES` the FAA programs at the root. Every write bumps the
`Meta {key: 'commits'}` counter. The store `opfs://tailchain-trips` is created by the first flight you add.
Undo takes back the last write whole, in a commit of its own (so an add and its Undo read "2 commits"; a commit
number is never reused), and "Clear all my data" deletes the store's folder. With no trips, the list offers
"Add OH5376 (the story's flight)", which writes the story's flight without leaving Your trips.

"Download the claim" saves `claim-<flight>-<date>.json`: that flight's subgraph (14 nodes and 15 relationships
for OH5376 on 21 Sep), its counts, and a `cypher` field that rebuilds it with
`relate query --database claim.rl < claim-<flight>-<date>.cypher`. "Printable summary" saves the same graph as
an HTML page: the verdict, the chain with BTS minutes, the FAA program, the SHA-256 of each query, and the
US DOT commitment. The page says whose delay it was, never that anything is owed. No request carries a trip:
the trips worker fetches only the static query files and the WASM.

## What an answer reads

Each answer runs `why_late`, `chain`, `aircraft` and `advisory`, plus `tail_previous` when the trace ends
with no linked earlier leg (the CLI's `tail_break`). The graph card runs `context.cypher` as soon as the
answer's legs are loaded. The Decision node and the "Decided before" line run `decision.cypher` and
`precedents.cypher`, and "Judged by agents" runs `judgments.cypher`; Decisions load last, so on a first visit they show precomputed rows or wait for the
whole graph. A typed number that no airline operates that day is looked up as a ticket number
(`flight_lookup_marketed.cypher`).

For a controllable answer, "What this means for you" quotes US DOT's Airline Customer Service Dashboard
(`data/dot_commitments.json`, page updated 10 Dec 2024) for the airline that sold the flight (`MARKETED_BY`, else the
operator): what it commits to, the wait when it left 3 hours or more late, what it does not commit to, and when
another airline operated it, that the dashboard does not say whether partner-operated flights are covered. It never
says anything is owed. A flight number with no leg that day ends in "No flight UA9999 on 21 Sep in this graph."; the
first heading names the flight the link asks for before any module loads.

## What happens next, and the maps

"What happens next?" starts from the answer's root (the asked flight when there is none). `forward.cypher`
walks `NEXT_ON_TAIL` forward up to 6 flights; each later flight gets the delay minus the slack in its turn
(`carry` of `tailchain/counterfactual.py`), from the moment the root left, and the walk stops at the first
turn that brings it under 15 min. The panel labels these as a forecast carried forward from the root's actual
departure through each scheduled turn, so they differ from the graph card's "passed on" minutes, which come from each
flight's recorded arrival (OH5376: 190, 190, 178 forward; 186, 193, 156 passed on). `bank.cypher` counts, for the root and each later flight, the bank departures
due out before it landed plus 30 min. For OH5376 the card reads "35 departures it could not connect to at
Washington and Philadelphia": 12 and 21 at Washington, 2 of 3 at Philadelphia (a fourth bank, 0 of 24, is left
out). The third bank's flight landed 6 min early; the rule counts it anyway, as `bank_exposure.cypher` does.

The blast radius runs `queries/blast_radius.cypher`, the CLI's statement, once the whole graph is loaded. For
PHL, 21 Sep 14:00-18:00Z and 300 km it prints the CLI's line: 20 airports, 85 departures cancelled, and 72 legs
reached 1 to 4 hops later. The event replay runs `replay.cypher` for one day and recomputes the knock-on in the
page at each slider time. The maps use no tiles and no CDN.

## Rebuild the first paint after the data changes

If `data/demo.json.gz` or `data/ledger.json.gz` changes, run this; the page ignores a `first.json` whose
`demo_version` differs:

```bash
node web/export/precompute_first.mjs
```

## Run the tests

```bash
node --test tests/web/*.test.mjs
```

`decision.test.mjs` pins the exact sentences of `05` §8 and the `13` §2 fixture cases.
`context.test.mjs` pins the graph card's model and layout, "Decided before", the codeshare sentence,
"What this means for you" and `tail_break`.
`trips.test.mjs` writes OH5376 into a private in-memory store with `fetch` disabled. It requires the claim's
14 nodes and 15 relationships, rebuilds the store from the claim's Cypher, and checks Undo and the summary's
wording. `opfs-store.test.mjs` pins the store name, the completion marker, the `write()` guard, the messages, the
page-started build worker (no worker starts a worker) and the list of the page's own queries (no 404 probes).
`next.test.mjs` and `model.test.mjs` pin the carry rule, the bank card, the replay rule, the projection, the
blast tallies and the labels on recorded rows (`tests/web/fixtures/next_rows.json`). `connected.test.mjs` loads
`demo.json.gz` into Relate WASM and requires the hero's 35 and the CLI's blast line.
`ledger.test.mjs` pins `ledger.json.gz` (deterministic, the summary's numbers), loads it into Relate WASM with the
demo and requires AA2976's two overriding Judgments and the ledger's counts, the override wording, the graph card's
Judgment nodes, the first heading taken from the link, and DOT's commitments (DL1018 quotes Delta; OH5376 none).
`engine.test.mjs` loads `demo.json.gz` into Relate WASM in Node and requires the CLI's recorded
`--json` answers (`tests/web/fixtures/cli_why.json`) field for field.
