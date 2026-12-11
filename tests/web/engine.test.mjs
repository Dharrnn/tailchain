// The browser loader + the shared .cypher files + decision.mjs, end to end in Node on Relate WASM:
// load web/data/demo.json.gz (or $TC_DEMO), ask why_late for the hero pair, and require the CLI's exact sentences.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import init, { RelateDb } from '../../web/vendor/relate-wasm/relate.js';
import { loadDemo, query, planLoad } from '../../web/lib/engine.mjs';
import { why, decisionChain, minTurnParams, qppAgrees, tailBreak } from '../../web/lib/decision.mjs';

const root = new URL('../../', import.meta.url);
const demoPath = process.env.TC_DEMO ? new URL(`file://${process.env.TC_DEMO}`) : new URL('web/data/demo.json.gz', root);
const have = fs.existsSync(demoPath);
const text = (name) => {
  for (const dir of ['web/queries/', 'queries/']) {
    const u = new URL(`${dir}${name}.cypher`, root);
    if (fs.existsSync(u)) return fs.readFileSync(u, 'utf8');
  }
  throw new Error(`no query ${name}`);
};

let db, demo, table;
async function ready() {
  if (db) return;
  await init({ module_or_path: fs.readFileSync(new URL('web/vendor/relate-wasm/relate_bg.wasm', root)) });
  demo = JSON.parse(zlib.gunzipSync(fs.readFileSync(demoPath)).toString('utf8'));
  table = JSON.parse(fs.readFileSync(new URL('web/data/min_turn.json', root), 'utf8'));
  db = new RelateDb();
  loadDemo(db, demo);
}

test('phase plan: every leg in exactly one phase, the hero day first', { skip: !have && 'no demo.json.gz' }, async () => {
  await ready();
  const plan = planLoad(demo);
  assert.equal(plan.phases[0].name, 'hero');
  assert.equal(plan.phases.reduce((s, p) => s + p.legs.length, 0), plan.rows.length);
  assert.ok(plan.phases[0].legs.some((r) => r[0] === '2026-09-21:OH:5376:DCA'));
  assert.ok(plan.phases[0].legs.some((r) => r[0] === '2026-09-20:DL:1018:FLL'));
  assert.deepEqual(plan.phases.slice(1, 3).map((p) => p.name), ['2026-09-20', '2026-09-22']);
});

const SUMMARY = {
  '2026-09-21:OH:5376:DCA': 'OH5376 DCA→GRR arrived +140 min late; it started 3 flights back (8 h 51 min earlier, scheduled) on OH5626 RDU→DCA: an air-traffic (NAS) delay of 202 min, so it was not the airline\'s own delay (BTS: NAS).',
  '2026-09-20:DL:1018:FLL': 'DL1018 FLL→RDU arrived +377 min late; it started 2 flights back (7 h 53 min earlier, scheduled) on DL1279 TPA→RDU: a carrier (airline) delay of 392 min, so it was the airline\'s own delay.',
};

for (const [id, summary] of Object.entries(SUMMARY)) {
  test(`live why_late on Relate WASM answers ${id} word for word`, { skip: !have && 'no demo.json.gz' }, async () => {
    await ready();
    const { rows } = query(db, text('why_late'), { id, max_hops: 6 });
    const res = why(id, rows, table);
    const d = decisionChain(res);
    assert.equal(d.summary, summary);
    const qpp = query(db, text('why_root_qpp'), { id, max_hops: 6, threshold: 15, ...minTurnParams(table) });
    assert.equal(qppAgrees(res, qpp.rows[0]?.root_leg_id), true);
  });
}

test('PROFILE runs on the walk and on the CYPHER 25 statement', { skip: !have && 'no demo.json.gz' }, async () => {
  await ready();
  const strip = (t) => t.split('\n').filter((l) => !l.trim().startsWith('//')).join('\n');
  const prof = (t, p) => JSON.parse(db.execute(t, JSON.stringify(p)));
  const a = prof('PROFILE ' + strip(text('why_late')), { id: '2026-09-21:OH:5376:DCA', max_hops: 6 });
  assert.equal(a.error, null);
  assert.ok(a.plan?.root?.operator);
  const qpp = strip(text('why_root_qpp')).replace(/^\s*CYPHER 25\s*/, 'CYPHER 25 PROFILE ');
  const b = prof(qpp, { id: '2026-09-21:OH:5376:DCA', max_hops: 6, threshold: 15, ...minTurnParams(table) });
  assert.equal(b.error, null, b.error);
});

test('parity with the Python CLI (recorded --json) on every recorded leg', { skip: !have && 'no demo.json.gz' }, async () => {
  await ready();
  const { cases } = JSON.parse(fs.readFileSync(new URL('tests/web/fixtures/cli_why.json', root), 'utf8'));
  for (const [id, want] of Object.entries(cases)) {
    const res = why(id, query(db, text('why_late'), { id, max_hops: 6 }).rows, table);
    let d = decisionChain(res);
    if (d.end === 'no_link') ({ d } = tailBreak(d, res, query(db, text('tail_previous'), { id }).rows[0]));
    for (const k of Object.keys(want)) assert.deepEqual(d[k], want[k], `${id} ${k}`);
  }
});

test('the graph card, "Decided before" and the ticket number, live on Relate WASM (OH5376 / AA5376)', { skip: !have && 'no demo.json.gz' }, async () => {
  await ready();
  const { gather, gatherContext, gatherDecided, resolveFlight } = await import('../../web/lib/gather.mjs');
  const { precedentGroups } = await import('../../web/lib/context.mjs');
  const q = async (name, params) => query(db, text(name), params);
  const r = await resolveFlight('AA5376', '2026-09-21', q, Object.keys(table.carrier));
  assert.equal(r.kind, 'one');
  assert.equal(r.leg_id, '2026-09-21:OH:5376:DCA');
  assert.equal(r.marketed.text, 'AA5376 is sold by American Airlines (AA) and operated by PSA Airlines (OH) as OH5376');
  const c = await gather(r.leg_id, q, table);
  const ctx = await gatherContext(c, q);
  assert.deepEqual([...new Set(ctx.rows.map((x) => x.rel))].sort(), ['ARRIVES_IN', 'DEPARTS_IN', 'FLOWN_BY', 'FROM', 'TO', 'WAITED_DURING']);
  assert.ok(ctx.rows.some((x) => x.rel === 'WAITED_DURING' && x.key === '20260921-136' && x.overlap_min === 87));
  const dec = await gatherDecided(c, q);
  assert.equal(dec.decision.root_airport, 'RDU');
  assert.deepEqual(precedentGroups(dec.decision, dec.rows).map((g) => [g.by, g.total]),
    [['root_airport', 126], ['same_cause', 74], ['advisory', 17], ['tail', 5]]);
});
