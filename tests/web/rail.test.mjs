// The rail page's JS port against the Python adapter: the 4-train fixture (always), the whole recorded week (needs
// data/raw/finrail/), the three generic statements in Relate WASM, the state machine and the copy of 09 section 7.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import init, { RelateDb } from '../../web/vendor/relate-wasm/relate.js';
import * as L from '../../web/rail/live.mjs';
import { stateLine, dayLabel, cardHtml, pickCards } from '../../web/rail/view.mjs';

const root = new URL('../../', import.meta.url);
const read = (p) => fs.readFileSync(new URL(p, root));
const readJson = (p) => JSON.parse(read(p).toString('utf8'));
const fixture = readJson('generic/fixtures/finrail-tiny.json');
const expected = readJson('tests/web/fixtures/rail-parity.json');
const codes = readJson('web/rail/data/cause-codes.json');
const NAMES = ['root_cause', 'blast', 'cascade_multiplier'];
const queries = Object.fromEntries(NAMES.map((n) => [n, read(`web/rail/queries/${n}.cypher`).toString('utf8')]));
const rawDir = new URL('data/raw/finrail/', root);
const haveRaw = fs.existsSync(new URL('trains-2026-12-06.json.gz', rawDir));

let ready = false;
async function wasm() {
  if (!ready) { await init({ module_or_path: read('web/vendor/relate-wasm/relate_bg.wasm') }); ready = true; }
}
const NOW = Date.parse('2026-12-04T19:45:00Z');
const memStore = () => { const m = new Map(); return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v), m }; };
const okFetch = (log) => async (url) => {
  log?.push(String(url));
  return { ok: true, status: 200, json: async () => (String(url).includes('/trains/') ? fixture.trains : fixture.compositions) };
};
const failFetch = (status, log) => async (url) => { log?.push(String(url)); return { ok: false, status, json: async () => ({}) }; };
const recordedFetch = async () => {
  const buf = read('web/rail/data/finrail-2026-11-30.json.gz');
  return { ok: true, status: 200, arrayBuffer: async () => buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength) };
};
const refreshArgs = (over) => ({ RelateDb, queries, recordedUrl: 'data/finrail-2026-11-30.json.gz', codeLists: codes, now: NOW, ...over });

test('the page runs the generic statements byte for byte', () => {
  for (const n of NAMES) assert.equal(queries[n], read(`generic/queries/${n}.cypher`).toString('utf8'));
});

test('fixture: 4 jobs and 3 links equal the Python adapter at min turn 8', () => {
  const g = L.toGeneric(fixture.trains, fixture.compositions, codes);
  assert.equal(g.jobs.length, 4);
  assert.equal(g.links.length, 3);
  assert.equal(L.canonicalMapping(g.jobs, g.links), L.canonicalMapping(expected.fixture.jobs, expected.fixture.links));
  assert.ok(g.links.every((l) => l.slack_min === l.gap_min - 8));
  const j = g.jobs.find((x) => x.id === '2026-12-04:9864:LH');
  assert.equal(j.label, 'Z 9864 LH→HKI');
  assert.deepEqual(j.resources, ['94106004016-4']);
  assert.equal(g.domain.min_turn, 8);
});

test('whole recorded week: 8,748 jobs, 7,072 links and the same canonical SHA-256 as Python', { skip: !haveRaw && 'no data/raw/finrail/' }, () => {
  const day = (n) => `2026-12-0${n}`;
  const days = ['2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05', day(6)];
  const get = (name) => JSON.parse(zlib.gunzipSync(fs.readFileSync(new URL(`${name}.json.gz`, rawDir))).toString('utf8'));
  const trains = days.flatMap((d) => get(`trains-${d}`));
  const comps = days.flatMap((d) => get(`compositions-${d}`));
  const g = L.toGeneric(trains, comps, codes);
  assert.equal(g.jobs.length, expected.week.jobs);
  assert.equal(g.links.length, expected.week.links);
  const sha = crypto.createHash('sha256').update(L.canonicalMapping(g.jobs, g.links)).digest('hex');
  assert.equal(sha, expected.week.sha256);
});

test('cause classes, rounding, backoff, day labels', () => {
  const cls = { K2: 'controllable', L601: 'inherited', L602: 'inherited', L604: 'controllable', L606: 'not_controllable',
    L608: 'unknown', L1: 'unknown', L3: 'not_controllable', L302: 'not_controllable', I4: 'unknown', I1: 'not_controllable',
    A3: 'unknown', A1: 'unknown', S201: 'not_controllable', Q9: 'unknown', E1: 'unknown' };
  for (const [c, k] of Object.entries(cls)) assert.equal(L.causeClass(c), k, c);
  assert.deepEqual([0.5, 1.5, 2.5, 3.5, 2.4, 2.6, -0.5].map(L.pyRound), [0, 2, 2, 4, 2, 3, 0]);
  assert.deepEqual([1, 2, 3, 4, 9].map(L.backoff).map((ms) => ms / 60000), [10, 20, 30, 30, 30]);
  assert.equal(dayLabel('2026-12-04'), 'Fri 4 Dec');
  assert.equal(L.mins('2026-12-04T18:09:59', '2026-12-04T19:14:00'), 65);
  assert.equal(L.helsinkiDate(new Date('2026-12-04T22:30:00Z')), '2026-12-05');
});

test('Relate WASM answers the fixture with the same three statements: 9864 traced to 9863, K2, 25 min, 21 knock-on', async () => {
  await wasm();
  const g = L.toGeneric(fixture.trains, fixture.compositions, codes);
  const db = new RelateDb();
  try {
    L.loadGeneric(db, g);
    const w = L.whyQ(db, queries, '2026-12-04:9864:LH');
    assert.equal(w.decision, 'controllable');
    assert.equal(w.root_id, '2026-12-04:9863:HKI');
    assert.equal(w.hops, 1);
    assert.equal(w.rule, 'walk');
    assert.equal(w.cause_code, 'K2');
    assert.equal(w.cause_label, 'Kalustovika');
    assert.equal(w.cause_minutes, 25);
    assert.deepEqual(w.chain.map((c) => c.delay_min), [24, 30]);
    const b = L.blastQ(db, queries, '2026-12-04:9863:HKI');
    assert.equal(b.knock_on_min, 21);
    assert.equal(b.downstream[0].passed_in, 19);
    assert.equal(L.whyQ(db, queries, 'nope'), null);
    const a = L.analyse(db, g, queries, NOW);
    assert.equal(a.day, '2026-12-04');
    assert.equal(a.counts.late_day, 2);
    assert.equal(a.counts.late_now, 1);
    assert.equal(a.late[0].note.kind, 'decided');
    assert.equal(a.cascade[0].cause_class, 'controllable');
  } finally { db.free(); }
});

test('a late job with no outbound link is answered locally (blast.cypher raises there)', async () => {
  await wasm();
  const g = L.toGeneric(fixture.trains, fixture.compositions, codes);
  const only = { ...g, jobs: g.jobs.filter((j) => j.id.includes(':9864:')), links: [], };
  only.causes = g.causes; only.locations = g.locations;
  const db = new RelateDb();
  try {
    L.loadGeneric(db, only);
    const a = L.analyse(db, only, queries, NOW);
    assert.equal(a.late[0].blast.no_link, true);
    assert.equal(a.late[0].blast.reached, 0);
    assert.equal(a.late[0].why.root_id, null);
  } finally { db.free(); }
});

test('whole recorded week in WASM equals the Python store: decisions and cascade', { skip: !fs.existsSync(new URL('web/rail/data/finrail-2026-11-30.json.gz', root)) }, async () => {
  await wasm();
  const g = JSON.parse(zlib.gunzipSync(read('web/rail/data/finrail-2026-11-30.json.gz')).toString('utf8'));
  const db = new RelateDb();
  try {
    L.loadGeneric(db, g);
    const lateIds = g.jobs.filter((j) => j.cancelled || (j.delay_min ?? -1) >= 3).map((j) => j.id);
    const dec = {};
    for (const id of lateIds) { const d = L.whyQ(db, queries, id).decision; dec[d] = (dec[d] ?? 0) + 1; }
    assert.deepEqual(dec, { controllable: 173, not_controllable: 562, untraceable: 138 });
    const c = L.cascadeQ(db, queries);
    assert.deepEqual(c.map((r) => [r.cause_class, r.origins, r.origin_min, r.knock_on_min, r.multiplier]),
      [['not_controllable', 528, 3635, 260, 1.072], ['controllable', 165, 1232, 69, 1.056], ['uncoded', 90, 444, 13, 1.029], ['unknown', 22, 179, 2, 1.011]]);
  } finally { db.free(); }
});

test('refresh: live, then not due (no fetch), then quiet when nobody is late', async () => {
  await wasm();
  const store = memStore();
  const log = [];
  const r1 = await L.refresh(refreshArgs({ fetchImpl: okFetch(log), store }));
  assert.equal(r1.state, 'live');
  assert.equal(r1.fetched, true);
  assert.equal(log.length, 2, '2 requests per fetch');
  assert.ok(log.every((u) => u.includes('2026-12-04')) && log.some((u) => u.includes('/trains/')) && log.some((u) => u.includes('/compositions/')));
  assert.equal(r1.counts.late_now, 1);
  assert.equal(r1.attribution, 'Source: Fintraffic / digitraffic.fi, license CC 4.0 BY');
  assert.equal(r1.next_at, NOW + L.REFRESH_MS);
  const r2 = await L.refresh(refreshArgs({ fetchImpl: okFetch(log), store, now: NOW + 60000 }));
  assert.equal(r2.fetched, false);
  assert.equal(log.length, 2, 'a second call inside 5 min does not fetch');
  assert.equal(r2.state, 'live');
  // two hours later the same data has nobody late in the last 60 min and nothing running
  const quiet = await L.refresh(refreshArgs({ fetchImpl: okFetch(), store: memStore(), now: Date.parse('2026-12-04T22:00:00Z') }));
  assert.equal(quiet.state, 'quiet');
  assert.equal(quiet.counts.late_now, 0);
});

test('refresh: failing with a cache is stale, backs off 10/20/30 min and does not refetch inside the backoff', async () => {
  await wasm();
  const store = memStore();
  await L.refresh(refreshArgs({ fetchImpl: okFetch(), store }));
  const log = [];
  let now = NOW + L.REFRESH_MS;
  const s1 = await L.refresh(refreshArgs({ fetchImpl: failFetch(403, log), store, now }));
  assert.equal(s1.state, 'stale');
  assert.equal(s1.error, 'HTTP 403');
  assert.equal(s1.failures, 1);
  assert.equal(s1.retry_at, now + 10 * 60000);
  assert.equal(s1.fetched_at, NOW);
  const during = await L.refresh(refreshArgs({ fetchImpl: failFetch(403, log), store, now: now + 5 * 60000 }));
  assert.equal(log.length, 2, 'only the one failed fetch (2 requests): backoff running');
  assert.equal(during.state, 'stale');
  now += 10 * 60000;
  const s2 = await L.refresh(refreshArgs({ fetchImpl: failFetch(500, log), store, now }));
  assert.equal(s2.retry_at, now + 20 * 60000);
  now += 20 * 60000;
  const s3 = await L.refresh(refreshArgs({ fetchImpl: failFetch(500, log), store, now }));
  assert.equal(s3.retry_at, now + 30 * 60000);
  now += 30 * 60000;
  const s4 = await L.refresh(refreshArgs({ fetchImpl: failFetch(500, log), store, now }));
  assert.equal(s4.retry_at, now + 30 * 60000, 'capped at 30 min');
  const back = await L.refresh(refreshArgs({ fetchImpl: okFetch(), store, now: s4.retry_at }));
  assert.ok(['live', 'quiet'].includes(back.state), 'the data is an hour old by now: quiet is right');
  assert.equal(back.failures, 0);
  assert.equal(back.error, null);
});

test('refresh: failing with no cache loads the recorded week; a network error shows its message', async () => {
  await wasm();
  const store = memStore();
  const bad = async () => { throw new TypeError('Failed to fetch'); };
  const res = await L.refresh(refreshArgs({ fetchImpl: async (u) => (String(u).includes('finrail') ? recordedFetch() : bad()), store }));
  assert.equal(res.state, 'recorded');
  assert.equal(res.error, 'Failed to fetch');
  assert.equal(res.day, '2026-12-06');
  assert.equal(res.running.length, 0);
  assert.equal(res.counts.jobs, 8748);
  assert.equal(res.source, 'recorded');
  assert.equal(L.headline(res).startsWith('Recorded data, not live: live feed unavailable from this network right now (Failed to fetch); showing the recorded week from 2026-11-30, its last day 2026-12-06, as of its last arrival, '), true);
  assert.match(L.headline(res), /Helsinki time\. Next try at \d\d:\d\d\.$/);
});

test('headline(): the one-line status for each state', async () => {
  await wasm();
  assert.equal(L.headline(null), "Loading: fetching today's trains and compositions from Digitraffic…");
  const live = await L.refresh(refreshArgs({ fetchImpl: okFetch(), store: memStore() }));
  assert.equal(L.headline(live), 'Live, as of 2026-12-04 19:45 Helsinki time: 1 job(s) arrived ≥ 3 min late in the last 60 min, 0 train(s) running late now.'.replace('19:45', L.headline(live).match(/as of [\d-]+ ([\d:]+)/)[1]));
  const quiet = await L.refresh(refreshArgs({ fetchImpl: okFetch(), store: memStore(), now: Date.parse('2026-12-04T22:00:00Z') }));
  assert.match(L.headline(quiet), /^Live, as of 2026-12-0[45] \d\d:\d\d Helsinki time: no late trains right now \(none ≥ 3 min late arrived in the last 60 min, none running late\)\.$/);
  const store = memStore();
  await L.refresh(refreshArgs({ fetchImpl: okFetch(), store }));
  const stale = await L.refresh(refreshArgs({ fetchImpl: failFetch(403), store, now: NOW + L.REFRESH_MS }));
  assert.match(L.headline(stale), /^Not live: live feed unavailable from this network right now \(HTTP 403\); showing the cached fetch from 2026-12-04 \d\d:\d\d Helsinki time\. Next try at \d\d:\d\d\.$/);
});

test('the six state lines of 09 section 7, exact', async () => {
  await wasm();
  assert.deepEqual(stateLine(null), { state: 'loading', headline: "Loading today's Finnish trains…", detail: '', dot: 'grey' });
  const err = stateLine(null, new Error('web/rail/queries/blast.cypher: HTTP 404'));
  assert.equal(err.state, 'error');
  assert.equal(err.headline, 'The trains did not load');
  assert.equal(err.detail, 'web/rail/queries/blast.cypher: HTTP 404');
  assert.equal(err.dot, 'red');
  const store = memStore();
  const live = await L.refresh(refreshArgs({ fetchImpl: okFetch(), store }));
  const l = stateLine(live);
  assert.equal(l.state, 'live');
  assert.match(l.headline, /^Live, as of \d\d:\d\d Helsinki time$/);
  assert.equal(l.detail, '1 train journeys arrived 3 min or more late in the last hour; 0 running late now.');
  assert.equal(l.dot, 'amber');
  const quiet = stateLine(await L.refresh(refreshArgs({ fetchImpl: okFetch(), store: memStore(), now: Date.parse('2026-12-04T22:00:00Z') })));
  assert.equal(quiet.state, 'quiet');
  assert.equal(quiet.detail, 'No late trains right now.');
  const stale = stateLine(await L.refresh(refreshArgs({ fetchImpl: failFetch(403), store, now: NOW + L.REFRESH_MS })));
  assert.equal(stale.state, 'stale');
  assert.match(stale.headline, /^Cached at \d\d:\d\d Helsinki time$/);
  assert.match(stale.detail, /^Digitraffic answered HTTP 403 from this network just now, so this is the last good fetch\. Next try at \d\d:\d\d Helsinki time\.$/);
  assert.equal(stale.dot, 'ring');
  const rec = stateLine(await L.refresh(refreshArgs({ fetchImpl: async (u) => (String(u).includes('finrail') ? recordedFetch() : { ok: false, status: 403, json: async () => ({}) }), store: memStore() })));
  assert.equal(rec.state, 'recorded');
  assert.equal(rec.headline, 'Live feed unavailable from this network');
  assert.match(rec.detail, /^Digitraffic answered HTTP 403 from this network, so this shows the recorded week that starts Mon 30 Nov: its last day, Sun 6 Dec, as of its last arrival at \d\d:\d\d Helsinki time\. On a network Digitraffic serves, this is today's live data\. Next try at \d\d:\d\d Helsinki time\.$/);
});

test('cards: traced chains first, oldest first, root boxed, class words', async () => {
  await wasm();
  const live = await L.refresh(refreshArgs({ fetchImpl: okFetch(), store: memStore() }));
  const cards = pickCards(live.late);
  assert.ok(cards.length <= 8);
  const html = cardHtml(cards[0], true);
  assert.match(html, /Started 1 journey back: the operator&#39;s own/);
  assert.match(html, /operator code K2, Kalustovika, 25 min/);
  assert.ok(html.indexOf('Z 9863 HKI→LH') < html.indexOf('Z 9864 LH→HKI</b><span>'), 'oldest first');
  assert.match(html, /in the last hour/);
});
