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
`?leg=2026-09-21:OH:5376:DCA`, `&graph=1` (opens the graph), `#hood` (Under the hood). No build step, no
npm at run time, no COOP/COEP headers needed.

## Files

| Path | What it does |
|---|---|
| `index.html`, `first.css` | the page and its V1 design tokens (`09` §1) |
| `app.js` | boot, the worker client, lookup, answer, Back panel, Cypher sheet, Cypher box |
| `graph.mjs` | the deciding path as an SVG graph |
| `worker.js` | the Relate store: phased load, per-query readiness, query, PROFILE, classify, read-only box |
| `lib/engine.mjs` | schema, bulk loaders (`08` §4, verbatim), the phase plan, REACH |
| `lib/decision.mjs` | `attribute`, `bts_rule_root`, `decision_chain` ported from the Python reference |
| `lib/answer.mjs` | the page's words (`09` §3.3-§3.9) |
| `lib/gather.mjs` | the fixed list of queries one answer reads |
| `lib/cypher.mjs` | the read-only box's guard and the PROFILE helpers (`08` §7) |
| `export/precompute_first.mjs` | writes `data/first.json`, the first paint's rows |
| `vendor/relate-wasm/` | `@relate/relate-wasm` 1.6.0, vendored |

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
`engine.test.mjs` loads `demo.json.gz` into Relate WASM in Node and requires the CLI's recorded
`--json` answers (`tests/web/fixtures/cli_why.json`) field for field.
