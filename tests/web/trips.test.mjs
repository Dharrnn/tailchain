// Your trips and the claim file (spec 11 §3-§4, graph 03 §6), in Node on Relate WASM: the public answer for OH5376
// is computed from demo.json.gz, written into a separate in-memory private store by web/lib/tripstore.mjs, exported
// by web/lib/claim.mjs, and the whole flow runs with fetch disabled (nothing leaves the store).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import init, { RelateDb } from '../../web/vendor/relate-wasm/relate.js';
import { loadDemo, query } from '../../web/lib/engine.mjs';
import { why, decisionChain } from '../../web/lib/decision.mjs';
import { recordParams, legRef, addFlight, undoLast, exportDump, listTrips, labelCounts, decisionId, METHOD,
  STATEMENTS, DECISION_FILES, DEFAULT_TRIP } from '../../web/lib/tripstore.mjs';
import { selectFlight, claimJson, claimName, summaryHtml, sha256Hex, lit, cypherScript } from '../../web/lib/claim.mjs';

const root = new URL('../../', import.meta.url);
const demoPath = new URL('web/data/demo.json.gz', root);
const have = fs.existsSync(demoPath);
const read = (p) => fs.readFileSync(new URL(p, root), 'utf8');
const text = (name) => {
  for (const dir of ['web/queries/', 'queries/']) {
    const u = new URL(`${dir}${name}.cypher`, root);
    if (fs.existsSync(u)) return fs.readFileSync(u, 'utf8');
  }
  throw new Error(`no query ${name}`);
};
const HERO = '2026-09-21:OH:5376:DCA';
const TRIP = 'trip:test';

let pub, demo, table, texts, queries, queryHash;
async function ready() {
  if (pub) return;
  await init({ module_or_path: fs.readFileSync(new URL('web/vendor/relate-wasm/relate_bg.wasm', root)) });
  demo = JSON.parse(zlib.gunzipSync(fs.readFileSync(demoPath)).toString('utf8'));
  table = JSON.parse(read('web/data/min_turn.json'));
  pub = new RelateDb();
  loadDemo(pub, demo);
  texts = Object.fromEntries(STATEMENTS.map((n) => [n, text(n)]));
  queries = await Promise.all(DECISION_FILES.map(async (file) => ({ file, text: read(file), sha256: await sha256Hex(read(file)) })));
  queryHash = await sha256Hex(Buffer.concat(DECISION_FILES.map((f) => fs.readFileSync(new URL(f, root)))));
}
function answer(id) {
  const res = why(id, query(pub, text('why_late'), { id, max_hops: 6 }).rows, table);
  const d = decisionChain(res);
  const waits = d.root ? query(pub, text('root_waits'), { id: d.root.leg_id }).rows : [];
  return { res, d, waits };
}
function add(db, id, trip = TRIP) {
  const { res, d, waits } = answer(id);
  const params = recordParams({ res, d }, waits, { trip, queryHash });
  return addFlight(db, texts, { trip, name: DEFAULT_TRIP, leg: legRef(res), params });
}
const noFetch = () => {
  const real = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = () => { calls++; throw new Error('no fetch in the trips store'); };
  return () => { globalThis.fetch = real; return calls; };
};

test('the method and query hash are the public Decisions\' own (tailchain/decisions.py)', { skip: !have && 'no demo' }, async () => {
  await ready();
  assert.equal(METHOD, demo.decision_meta.method);
  assert.equal(queryHash, demo.decision_meta.query_hash);
});

test('add writes the 03 §6 graph in one transaction; the claim for one flight has 14 nodes and 15 relationships', { skip: !have && 'no demo' }, async () => {
  await ready();
  const restore = noFetch();
  const db = new RelateDb();
  const r = add(db, HERO);
  assert.equal(r.seq, 1);
  assert.equal(r.row.decision_id, `why:${HERO}@me`);
  assert.deepEqual(r.undo, { decision_id: decisionId(HERO), trip: TRIP, leg_id: HERO, seq: 1, tripNew: true, includeNew: true });
  const { trips, commits } = listTrips(db);
  assert.equal(commits, 1);
  assert.equal(trips.length, 1);
  assert.equal(trips[0].decisions[0].verdict, 'not_controllable');
  assert.equal(trips[0].legs[0].flight, 'OH5376');
  const dump = exportDump(db, texts, { trip: TRIP, queries });
  const sel = selectFlight(dump, TRIP, decisionId(HERO));
  const claim = claimJson(sel, { exportedAt: '2026-12-11T00:00:00.000Z' });
  assert.equal(claim.counts.nodes, 14);
  assert.equal(claim.counts.relationships, 15);
  assert.deepEqual(claim.counts.labels, { AdvisoryRef: 1, Commitment: 1, Decision: 1, LegRef: 7, Meta: 1, Query: 2, Trip: 1 });
  assert.deepEqual(claim.counts.types, { ABOUT: 1, CHAIN: 7, CITES: 1, COMMITMENT: 1, COMPUTED_BY: 2, HAS_DECISION: 1, INCLUDES: 1, ROOTED_AT: 1 });
  assert.equal(claim.decision.verdict, 'not_controllable');
  assert.equal(claim.decision.cause, 'NAS');
  assert.ok(claim.nodes.some((n) => n.labels[0] === 'AdvisoryRef' && n.properties.id === '20260921-136'));
  const chain = claim.nodes.filter((n) => n.labels[0] === 'LegRef');
  assert.ok(chain.every((n) => n.properties.origin && n.properties.sched_dep_utc));   // CHAIN copies the leg's columns
  const rootLeg = chain.find((n) => n.properties.leg_id === claim.decision.root_leg_id);
  assert.ok(rootLeg.properties.nas_min >= 15);                                        // with BTS's own minutes
  assert.equal(claimName(claim), 'claim-OH5376-2026-09-21');
  assert.equal(restore(), 0);
});

test('the claim\'s Cypher rebuilds the same graph in a new store', { skip: !have && 'no demo' }, async () => {
  await ready();
  const db = new RelateDb();
  add(db, HERO);
  const claim = claimJson(selectFlight(exportDump(db, texts, { trip: TRIP, queries }), TRIP, decisionId(HERO)), { exportedAt: 'now' });
  const fresh = new RelateDb();
  const envs = fresh.executeScript(claim.cypher, null).map((e) => JSON.parse(e));
  assert.ok(envs.every((e) => !e.error), JSON.stringify(envs.find((e) => e.error)));
  const last = envs[envs.length - 1].rows;
  assert.deepEqual(last, [{ trip: DEFAULT_TRIP, flight: 'OH5376', date: '2026-09-21', verdict: 'not_controllable', cause: 'NAS' }]);
  assert.deepEqual(labelCounts(fresh), claim.counts.labels);
});

test('undo takes the last write back whole; a second flight keeps its own claim', { skip: !have && 'no demo' }, async () => {
  await ready();
  const db = new RelateDb();
  const empty = labelCounts(db);
  const a = add(db, HERO);
  const one = labelCounts(db);
  const b = add(db, '2026-09-20:DL:1018:FLL');
  assert.equal(b.seq, 2);
  assert.equal(b.undo.tripNew, false);
  assert.equal(add(db, HERO).already, true);            // decided already: no second write
  assert.throws(() => undoLast(db, a.undo), /Only the last write/);
  const u = undoLast(db, b.undo);
  assert.equal(u.deleted, 1);
  assert.deepEqual(labelCounts(db), one);
  assert.deepEqual(Object.keys(empty), []);
  // the undo is a commit of its own: the counter reads 3 (commits are numbered, never reused), so the first write is
  // not the last one any more
  assert.equal(u.seq, 3);
  assert.equal(listTrips(db).commits, 3);
  assert.throws(() => undoLast(db, a.undo), /Only the last write/);
  assert.equal(add(db, '2026-09-20:DL:1018:FLL').seq, 4);
});

test('undo of the only flight leaves no trip, Decision or reference behind', { skip: !have && 'no demo' }, async () => {
  await ready();
  const db = new RelateDb();
  const a = add(db, HERO);
  undoLast(db, a.undo);
  const left = labelCounts(db);
  assert.deepEqual(Object.keys(left), ['Meta']);   // only the commit counter: commits are numbered, never reused
  assert.deepEqual(listTrips(db), { trips: [], commits: 2 });   // the add and its undo: two commits, nothing left
});

test('the summary says whose delay it was, cites the DOT source, and never says anything is owed', { skip: !have && 'no demo' }, async () => {
  await ready();
  const db = new RelateDb();
  add(db, HERO);
  const claim = claimJson(selectFlight(exportDump(db, texts, { trip: TRIP, queries }), TRIP, decisionId(HERO)), { exportedAt: 'now' });
  const html = summaryHtml(claim, { name: claimName(claim), sha256: 'abc' });
  assert.match(html, /OH5376 on 2026-09-21: not the airline’s own delay \(BTS: NAS\)/);
  assert.match(html, /transportation\.gov\/airconsumer\/airline-customer-service-dashboard/);
  assert.match(html, /does not say anything is owed/);
  assert.match(html, /20260921-136/);
  for (const q of queries) assert.ok(html.includes(q.sha256));
  const owed = html.match(/[^.]*\b(owed|entitled|compensation)\b[^.]*/gi) ?? [];
  assert.ok(owed.every((s) => /not say anything is owed|nothing here says anything is owed/.test(s)), owed.join(' | '));
  assert.doesNotMatch(html, /<script|<link|src=/);
});

test('lit and the script layout', () => {
  assert.equal(lit(null), 'null');
  assert.equal(lit('a"b'), '"a\\"b"');
  assert.equal(lit([1, 'x']), '[1, "x"]');
  assert.equal(lit({ a: 1, b: null, 'odd key': true }), '{a: 1, `odd key`: true}');
  const sel = { nodes: [{ k: 'x', labels: ['Trip'], props: { id: 't' } }], rels: [], at: new Map([['x', 0]]) };
  const s = cypherScript(sel, { title: 'T', exportedAt: 'now' });
  assert.match(s, /^\/\/ TailChain claim file: T\. 1 nodes and 0 relationships/);
  assert.match(s, /CREATE \(n0:Trip \{id: "t"\}\);\n/);
  assert.ok(s.endsWith('\n'));
});
