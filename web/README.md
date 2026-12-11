# TailChain web page

<!-- Type: How-to -->

- **Status:** Live
- **Last reviewed:** 2026-12-11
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
`?leg=2026-09-21:OH:5376:DCA`, `&graph=1` (opens the graph), `#hood` (Under the hood). No build step, no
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
| `lib/cypher.mjs` | the read-only box's guard and the PROFILE helpers (`08` §7) |
| `export/precompute_first.mjs` | writes `data/first.json`, the first paint's rows |
| `vendor/relate-wasm/` | `@relate/relate-wasm` 1.6.0, vendored |

## What an answer reads

Each answer runs `why_late`, `chain`, `aircraft` and `advisory`, plus `tail_previous` when the trace ends
with no linked earlier leg (the CLI's `tail_break`). The graph card runs `context.cypher` as soon as the
answer's legs are loaded. The Decision node and the "Decided before" line run `decision.cypher` and
`precedents.cypher`; Decisions load last, so on a first visit they show precomputed rows or wait for the
whole graph. A typed number that no airline operates that day is looked up as a ticket number
(`flight_lookup_marketed.cypher`).

## Rebuild the first paint after the data changes

If `data/demo.json.gz` changes, run this; the page ignores a `first.json` whose `demo_version` differs:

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
`engine.test.mjs` loads `demo.json.gz` into Relate WASM in Node and requires the CLI's recorded
`--json` answers (`tests/web/fixtures/cli_why.json`) field for field.
