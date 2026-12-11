// node web/export/precompute_first.mjs — the first paint's rows (spec 08 §1 "paint before the engine").
// Loads web/data/demo.json.gz into Relate WASM in Node with the page's own loader, runs the page's own lookup and
// gather (web/lib/gather.mjs) for the example flights, and records every call's rows in web/data/first.json.
// The page paints from them, labelled precomputed, and replaces them with the live store's answer once it opens.
// Re-run it whenever demo.json.gz changes (the page ignores a file whose demo_version differs).
import fs from 'node:fs';
import zlib from 'node:zlib';
import init, { RelateDb } from '../vendor/relate-wasm/relate.js';
import { loadDemo, query } from '../lib/engine.mjs';
import { gather, gatherContext, gatherDecided, resolveFlight, keyOf } from '../lib/gather.mjs';

const web = new URL('../', import.meta.url);
const EXAMPLES = [['OH5376', '2026-09-21'], ['DL1018', '2026-09-20'], ['YX3459', '2026-09-21'], ['DL3161', '2026-09-21'], ['AA5376', '2026-09-21']];
const text = (name) => {
  for (const u of [new URL(`queries/${name}.cypher`, web), new URL(`../queries/${name}.cypher`, web)]) if (fs.existsSync(u)) return fs.readFileSync(u, 'utf8');
  throw new Error(`no query ${name}`);
};

await init({ module_or_path: fs.readFileSync(new URL('vendor/relate-wasm/relate_bg.wasm', web)) });
const demo = JSON.parse(zlib.gunzipSync(fs.readFileSync(new URL('data/demo.json.gz', web))).toString('utf8'));
const table = JSON.parse(fs.readFileSync(new URL('data/min_turn.json', web), 'utf8'));
const db = new RelateDb();
const t0 = Date.now();
loadDemo(db, demo);
const calls = {};
const q = async (name, params) => {
  const r = query(db, text(name), params);
  calls[keyOf(name, params)] = r.rows;
  return r;
};
await q('airports', {});
for (const [f, d] of EXAMPLES) {
  const r = await resolveFlight(f, d, q, Object.keys(table.carrier));
  if (r.kind !== 'one') throw new Error(`${f} ${d}: ${r.kind}`);
  const g = await gather(r.leg_id, q, table);
  const ctx = await gatherContext(g, q);
  const dec = await gatherDecided(g, q);
  console.log(f, d, g.d.decision, g.d.summary.slice(0, 80), `| ${ctx.rows.length} context rows, ${dec.rows.length} precedents`);
}
const out = { format: 1, note: 'Rows of the page\'s own queries for the example flights, recorded by web/export/precompute_first.mjs on Relate WASM in Node; the page paints from them until its live store answers.',
  demo_version: demo.meta?.version ?? null, made_ms: Date.now() - t0, calls };
fs.writeFileSync(new URL('data/first.json', web), JSON.stringify(out) + '\n');
console.log('web/data/first.json:', Object.keys(calls).length, 'calls,', fs.statSync(new URL('data/first.json', web)).size, 'bytes');
