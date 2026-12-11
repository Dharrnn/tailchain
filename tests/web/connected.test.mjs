// The two connected-context views end to end on Relate WASM in Node: load web/data/demo.json.gz (or $TC_DEMO), then
// the hero's forward walk and banks (spec 09 §3.5: "35 departures it could not connect to at Washington and
// Philadelphia") and the blast radius the CLI prints for PHL, 21 Sep 14:00-18:00Z (20 airports; 85 cancelled; 72 legs
// reached downstream). Also pins the worker's readiness for bank.cypher: it must wait for the bank's departures' days.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import init, { RelateDb } from '../../web/vendor/relate-wasm/relate.js';
import { loadDemo, query, planLoad, reacher } from '../../web/lib/engine.mjs';
import { forwardChain, forwardNumber, bankSummary, bankNumber } from '../../web/lib/next.mjs';
import { blastModel, blastHeadline } from '../../web/lib/model.mjs';
import { makeWords } from '../../web/lib/answer.mjs';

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
const HERO_ROOT = '2026-09-21:OH:5626:RDU';

let db, demo, table;
async function ready() {
  if (db) return;
  await init({ module_or_path: fs.readFileSync(new URL('web/vendor/relate-wasm/relate_bg.wasm', root)) });
  demo = JSON.parse(zlib.gunzipSync(fs.readFileSync(demoPath)).toString('utf8'));
  table = JSON.parse(fs.readFileSync(new URL('web/data/min_turn.json', root), 'utf8'));
  db = new RelateDb();
  loadDemo(db, demo);
}

test('the hero forward and bank cards, live', { skip: !have && 'no demo.json.gz' }, async () => {
  await ready();
  const seed = query(db, text('why_late'), { id: HERO_ROOT, max_hops: 0 }).rows[0];
  const fw = query(db, text('forward'), { id: HERO_ROOT, max_hops: 6 }).rows;
  assert.equal(forwardNumber(forwardChain(seed, fw, table)), 'three later flights carried it, up to 190 min');
  const bank = query(db, text('bank'), { ids: [HERO_ROOT, ...fw.map((r) => r.leg_id)] }).rows;
  const W = makeWords(Object.fromEntries(demo.airports.map((a) => [a.iata, a])));
  const sum = bankSummary(bank, W.city);
  assert.deepEqual(sum.banks.map((b) => b.exposed), [12, 21, 2]);
  assert.equal(bankNumber(sum), '35 departures it could not connect to at Washington and Philadelphia');
});

test('the blast radius matches the CLI for PHL, 21 Sep 14:00-18:00Z, 300 km', { skip: !have && 'no demo.json.gz' }, async () => {
  await ready();
  const c = query(db, text('airport_centre'), { iata: 'PHL' }).rows[0];
  const from = '2026-09-21T14:00:00', to = '2026-09-21T18:00:00';
  const m = blastModel(query(db, text('blast_radius'), { lat: c.lat, lon: c.lon, radius_km: 300, from, to }).rows[0]);
  assert.equal(blastHeadline(m, 'PHL', 300, from, to), 'PHL within 300 km: 20 airports; 85 departures cancelled 2026-09-21T14:00:00→2026-09-21T18:00:00');
  assert.equal(m.cancelled[0].leg_id, '2026-09-21:YX:3606:EWR');   // the CLI's first line (15 §5)
  assert.equal(m.downstream, 72);
});

test('readiness: bank.cypher waits for the days its banks depart on (departs_in rows are [leg, bank])', { skip: !have && 'no demo.json.gz' }, async () => {
  await ready();
  const reach = reacher(demo, planLoad(demo).rows);
  const ids = reach('bank', { ids: ['2026-09-22:OH:5310:GRR'] });
  assert.ok(ids.length > 20, `only ${ids.length} legs reached`);
  assert.ok(ids.some((id) => id.startsWith('2026-09-22:') && id !== '2026-09-22:OH:5310:GRR'));
});
