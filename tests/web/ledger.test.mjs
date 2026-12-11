// The Judgment Ledger on the page (data/ledger.json.gz, judgments.cypher, ledger.cypher, "Judged by agents", the graph
// card's Judgment nodes), the first heading taken from the link, and US DOT's commitments under a controllable answer.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import init, { RelateDb } from '../../web/vendor/relate-wasm/relate.js';
import { loadDemo, query, ledgerSteps } from '../../web/lib/engine.mjs';
import { judgedSummary, citedLegs, judgmentHead, ledgerSummary, currentOf } from '../../web/lib/ledger.mjs';
import { contextModel, layoutContext } from '../../web/lib/context.mjs';
import { forAnswer, commitmentWords } from '../../web/lib/commitments.mjs';
import { gather, keyOf } from '../../web/lib/gather.mjs';

const root = new URL('../../', import.meta.url);
const read = (p) => fs.readFileSync(new URL(p, root));
const LEDGER_GZ = read('web/data/ledger.json.gz');
const LEDGER = JSON.parse(zlib.gunzipSync(LEDGER_GZ).toString('utf8'));
const SUMMARY = JSON.parse(read('results/ledger_summary.json'));
const AA2976 = '2026-09-21:AA:2976:ORD';

// Python's json.dumps(sort_keys=True, separators=(',', ':')) with ensure_ascii, for the version hash
const canon = (v) => (Array.isArray(v) ? `[${v.map(canon).join(',')}]`
  : v && typeof v === 'object' ? `{${Object.keys(v).sort().map((k) => `${canon(k)}:${canon(v[k])}`).join(',')}}`
    : typeof v === 'string' ? JSON.stringify(v).replace(/[\u007f-￿]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`)
      : JSON.stringify(v));

test('ledger.json.gz: deterministic (gzip mtime 0, rows sorted, version = SHA-256 of its body), the summary\'s headline', () => {
  assert.equal(LEDGER_GZ.readUInt32LE(4), 0);                       // gzip MTIME
  assert.equal(LEDGER_GZ[3] & 0x08, 0);                              // no file name in the header
  const ids = LEDGER.judgments.map((j) => j.id);
  assert.deepEqual(ids, [...ids].sort());
  assert.deepEqual(LEDGER.cites, [...LEDGER.cites].sort((a, b) => (a.join('\u0000') < b.join('\u0000') ? -1 : 1)));
  const { judgments, cites, supersedes, ledger, summary } = LEDGER;
  assert.equal(crypto.createHash('sha256').update(canon({ judgments, cites, supersedes, ledger, summary })).digest('hex'), LEDGER.version);
  assert.equal(judgments.length, 24);
  assert.equal(cites.length, 62);
  assert.equal(summary.commits, SUMMARY.commits);
  assert.equal(summary.unanimous, SUMMARY.between_agents.unanimous);
  assert.equal(summary.agree_with_tailchain, SUMMARY.with_tailchain.agree);
  assert.equal(LEDGER.demo_version, JSON.parse(read('web/data/first.json')).demo_version);
});

const py = new URL('.venv/bin/python', root);
// The JSON inside must match byte for byte; the deflate stream depends on the platform's zlib build (CI: Linux != macOS).
test('export_ledger.py writes the same JSON again', { skip: !fs.existsSync(py) && 'no .venv' }, () => {
  const body = () => crypto.createHash('sha256').update(zlib.gunzipSync(read('web/data/ledger.json.gz'))).digest('hex');
  const before = body();
  const r = spawnSync(py.pathname, ['web/export/export_ledger.py'], { cwd: root.pathname, encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(body(), before);
});

let db;
const text = (name) => read(`web/queries/${name}.cypher`).toString('utf8');
test('Relate WASM: the Judgments load ON the Decisions, CITES_LEG the legs; judgments.cypher and ledger.cypher read them', async () => {
  await init({ module_or_path: read('web/vendor/relate-wasm/relate_bg.wasm') });
  const demo = JSON.parse(zlib.gunzipSync(read('web/data/demo.json.gz')).toString('utf8'));
  db = new RelateDb();
  loadDemo(db, demo, LEDGER);
  const types = Object.fromEntries(query(db, 'MATCH (:Judgment)-[r]->() RETURN type(r) AS t, count(*) AS n').rows.map((r) => [r.t, r.n]));
  assert.deepEqual(types, { ON: 24, CITES_LEG: 62 });
  assert.equal(query(db, 'MATCH (j:Judgment) RETURN count(j) AS n').rows[0].n, 24);

  const rows = query(db, text('judgments'), { id: AA2976 }).rows;
  assert.deepEqual(rows.map((r) => [r.by, r.verdict, r.confidence, r.tailchain_verdict, r.current]),
    [['agent-b', 'controllable', 0.9, 'untraceable', true], ['agent-a', 'controllable', 0.9, 'untraceable', true]]);
  assert.deepEqual(rows[0].legs.map((l) => [l.leg_id, l.role, l.hops_back]),
    [['2026-09-21:AA:2131:ORD', 'chain', 2], ['2026-09-21:AA:2131:SAN', 'chain', 1], [AA2976, 'root', 0]]);
  assert.match(rows[0].rationale, /511 min as carrier/);
  assert.deepEqual(query(db, text('judgments'), { id: '2026-09-21:OH:5376:DCA' }).rows, []);

  const s = query(db, text('ledger'), {}).rows[0];
  assert.deepEqual([s.judgments, s.decisions, s.commits, s.unanimous, s.multi, s.agree, s.overrode],
    [24, 12, 48, SUMMARY.between_agents.unanimous, 12, SUMMARY.with_tailchain.agree, 24 - SUMMARY.with_tailchain.agree]);
  assert.deepEqual(s.agents, ['agent-a', 'agent-b', 'agent-c']);
  assert.equal(s.models.length, 1);
});

test('the precomputed first paint holds AA2976\'s Judgments, the same rows the live store gives', () => {
  const first = JSON.parse(read('web/data/first.json'));
  const pre = first.calls[keyOf('judgments', { id: AA2976 })];
  assert.equal(first.ledger_version, LEDGER.version);
  assert.deepEqual(pre, query(db, text('judgments'), { id: AA2976 }).rows);
});

const J = (by, verdict, tc = 'untraceable', extra = {}) => ({ judgment_id: `j@${by}`, by, verdict, confidence: 0.9, tailchain_verdict: tc, current: true, legs: [], ...extra });
test('judgedSummary: what TailChain decided and what the agents did with it', () => {
  assert.equal(judgedSummary([J('agent-a', 'controllable'), J('agent-b', 'controllable')]),
    'TailChain decided can’t tell (untraceable); two agents overrode it: both judged the airline’s own (controllable).');
  assert.equal(judgedSummary([J('agent-c', 'untraceable'), J('agent-b', 'not_controllable')]),   // WN2158 LAS
    'TailChain decided can’t tell (untraceable); one agent agreed, one overrode it: it judged not the airline’s (not_controllable).');
  assert.equal(judgedSummary([J('agent-a', 'not_controllable', 'not_controllable'), J('agent-b', 'not_controllable', 'not_controllable')]),
    'TailChain decided not the airline’s (not_controllable); both agents agreed.');
  assert.equal(judgedSummary([]), null);
  assert.equal(currentOf([J('a', 'x', 'y', { current: false })]).length, 0);   // a superseded Judgment is not counted
  assert.ok([judgedSummary([J('a', 'controllable'), J('b', 'controllable')])].every((t) => !/owed|claim/i.test(t)));
});

test('citedLegs and judgmentHead: oldest first, with role and how far back; the commit in the ledger', () => {
  const legs = citedLegs(J('a', 'controllable', 'untraceable', { legs: [
    { leg_id: AA2976, role: 'root', hops_back: 0, carrier: 'AA', flight: '2976', origin: 'ORD', dest: 'CLT', arr_delay: 615 },
    { leg_id: '2026-09-21:AA:2131:SAN', role: 'chain', hops_back: 1, carrier: 'AA', flight: '2131', origin: 'SAN', dest: 'ORD', arr_delay: 113 }] }));
  assert.deepEqual(legs.map((l) => [l.text, l.where]), [['AA2131 SAN→ORD +113', 'one back'], ['AA2976 ORD→CLT +615', 'this flight']]);
  const h = judgmentHead({ ...J('agent-b', 'controllable'), commit: 44, at: '2026-12-11T17:16:10Z' });
  assert.deepEqual([h.verdict, h.confidence, h.commit, h.agrees], ['the airline’s own (controllable)', 'confidence 0.90', 'commit 44, 2026-12-11 17:16Z', false]);
});

test('ledgerSummary: Under the hood\'s lines say three runs of one model is a consistency check, not proof', () => {
  const s = ledgerSummary(query(db, text('ledger'), {}).rows[0]);
  assert.equal(s.head, '24 Judgments on 12 open Decisions, 48 commits');
  assert.match(s.lines[1], /agreed on 11 of 12/);
  assert.match(s.lines[2], /^Three runs of one model \(Claude Sonnet\): a consistency check, not independent proof\.$/);
});

test('contextModel and layout: Judgment nodes ON the Decision, CITES_LEG only the shown legs, inside the drawing', () => {
  const leg = (id, i) => ({ leg_id: id, carrier: 'AA', flight: id.split(':')[2], origin: id.slice(-3), dest: 'CLT', sched_dep_utc: `2026-09-21T0${i}:00:00`, hops: i });
  const path = [leg(AA2976, 0), leg('2026-09-21:AA:2131:SAN', 1)];
  const d = { decision: 'untraceable', root: null };
  const judgments = query(db, text('judgments'), { id: AA2976 }).rows;
  const m = contextModel({ res: { path }, d, rows: [], judgments });
  const jn = m.nodes.filter((n) => n.kind === 'Judgment');
  assert.equal(jn.length, 2);
  assert.equal(m.edges.filter((e) => e.type === 'ON').length, 2);
  // AA2131 ORD (two back) is cited but not on this two-leg card: no edge to it, and the card does not grow for it
  assert.deepEqual([...new Set(m.edges.filter((e) => e.type === 'CITES_LEG').map((e) => e.to))].sort(), [AA2976, '2026-09-21:AA:2131:SAN'].sort());
  assert.equal(m.nodes.filter((n) => n.kind === 'Leg').length, 2);
  for (const width of [1216, 900, 358]) {
    const L = layoutContext(m, width, { labelOf: () => 'Chicago' });
    for (const a of L.nodes) {
      assert.ok(a.x >= 0 && a.y >= 0 && a.x + a.w <= L.width + 0.5 && a.y + a.h <= L.height, `${a.id} inside at ${width}`);
      for (const b of L.nodes) {
        if (a === b) continue;
        const apart = a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
        assert.ok(apart, `${a.id} and ${b.id} overlap at ${width}px`);
      }
    }
  }
  assert.equal(contextModel({ res: { path }, d, rows: [] }).nodes.some((n) => n.kind === 'Judgment'), false);
});

// ---- the first heading, from the link (index.html's inline script) -----------------------------------------------------
const html = read('web/index.html').toString('utf8');
const headingFor = (search) => {
  const code = html.match(/<script>\s*\/\/ The first heading[\s\S]*?<\/script>/)[0].replace(/<\/?script>/g, '');
  const el = { textContent: html.match(/<h2 class="a" id="first-h">([^<]*)<\/h2>/)[1] };
  new Function('location', 'document', 'URLSearchParams', code)({ search }, { getElementById: () => el }, URLSearchParams);
  return el.textContent;
};
test('the first heading names the asked flight before any module loads, never the story\'s flight for another one', () => {
  assert.doesNotMatch(html.match(/<h2 class="a" id="first-h">[^<]*<\/h2>/)[0], /OH5376/);
  assert.equal(headingFor('?flight=UA9999&date=2026-09-21'), 'Looking up UA9999 on 21 Sep 2026.');
  assert.equal(headingFor('?flight=ua%209999&date=2026-09-21'), 'Looking up UA9999 on 21 Sep 2026.');
  assert.equal(headingFor('?leg=2026-09-20:DL:1018:FLL'), 'Looking up 2026-09-20:DL:1018:FLL.');
  assert.equal(headingFor(''), 'Looking up OH5376 on 21 Sep 2026.');
  assert.equal(headingFor('?flight=<b>x</b>'), 'Looking up the flight.');
  // the not-found line names the asked day and month (app.js dayMonth), never a fixed "Sep"
  const app = read('web/app.js').toString('utf8');
  assert.match(app, /No flight \$\{r\.carrier \?\? ''\}\$\{r\.flight\} on \$\{dayMonth\(date\)\} in this graph\./);
  const dayMonth = new Function(`${app.match(/const MONTHS = .*\n/)[0]}${app.match(/const dayMonth = .*\n/)[0]}return dayMonth;`)();
  assert.deepEqual(['2026-09-21', '2026-10-01', 'nope'].map(dayMonth), ['21 Sep', '1 Oct', 'nope']);
  assert.equal(headingFor('?flight=UA9999&date=2026-10-01'), 'Looking up UA9999 on 1 Oct 2026.');
});

// ---- US DOT's commitments, tailchain/commitments.py for_answer ported ----------------------------------------------------
const DOT = JSON.parse(read('web/data/dot_commitments.json'));
const FIRST = JSON.parse(read('web/data/first.json'));
const TABLE = JSON.parse(read('web/data/min_turn.json'));
const pre = async (name, params) => {
  const k = keyOf(name, params);
  if (!(k in FIRST.calls)) throw new Error(`not precomputed: ${k}`);
  return { rows: FIRST.calls[k] };
};
test('DOT commitments: DL1018 (the airline\'s own) quotes Delta\'s row, a wait of 3 hours or more; OH5376 none', async () => {
  const c = await gather('2026-09-20:DL:1018:FLL', pre, TABLE);
  assert.equal(c.d.decision, 'controllable');
  const dc = forAnswer(c.d.decision, c.res.path[0], c.aircraft?.sold_as, DOT);
  assert.equal(dc.airline, 'Delta');
  assert.equal(dc.sold_by, 'DL');
  assert.equal(dc.operated_by, 'DL');
  assert.equal(dc.wait_min, 385);
  assert.equal(dc.wait_3h_or_more, true);
  assert.ok(dc.commits.includes(DOT.commitments.meal_3h));
  assert.ok(dc.does_not_commit.includes(DOT.commitments.cash_3h));
  assert.equal(dc.note, undefined);
  const x = commitmentWords(dc, DOT);
  assert.equal(x.waited, 'This flight left 6 h 25 min late: a wait of 3 hours or more.');
  assert.equal(x.cash, 'No airline on the dashboard commits to cash compensation.');
  assert.equal(x.cite.text, 'US DOT Airline Customer Service Dashboard, updated 10 Dec 2024');
  assert.equal(x.partner, null);
  const said = [x.lead, ...x.commits, x.notLead, ...x.not, x.waited, x.cash, x.cite.text];
  assert.ok(said.every((t) => !/\bowed?\b|claim|entitled|compensat(ed|ion) (is )?due/i.test(t.replace(DOT.commitments.cash_3h, '')) ));
  assert.doesNotMatch(read('web/app.js').toString('utf8').match(/function dotHtml[\s\S]*?\n\}/)[0], /\bowed?\b|claimable|entitled/i);

  const oh = await gather('2026-09-21:OH:5376:DCA', pre, TABLE);
  assert.equal(forAnswer(oh.d.decision, oh.res.path[0], oh.aircraft?.sold_as, DOT), null);
});

test('DOT commitments: sold by one airline, operated by another; an airline the dashboard does not list', () => {
  const dc = forAnswer('controllable', { carrier: 'OO', dep_delay: 40 }, 'UA', DOT);
  assert.equal(dc.airline, 'United');
  assert.match(dc.note, /United sold this flight; another airline \(OO\) operated it/);
  const x = commitmentWords(dc, DOT, 'SkyWest Airlines');
  assert.equal(x.partner, 'United sold this flight; SkyWest Airlines operated it. DOT’s dashboard does not say whether these commitments cover partner-operated flights.');
  assert.equal(x.waited, 'This flight left 40 min late: under the dashboard’s 3 hours.');
  const none = forAnswer('controllable', { carrier: 'YX', dep_delay: 200 }, 'YX', DOT);
  assert.deepEqual([none.listed, none.note], [false, 'DOT\'s dashboard lists no commitments for YX.']);
  assert.equal(forAnswer('not_controllable', { carrier: 'DL' }, 'DL', DOT), null);
});

test('ledgerSteps: nothing to load without a ledger (the page keeps working without the file)', () => {
  assert.deepEqual(ledgerSteps(null), []);
  assert.equal(ledgerSteps(LEDGER).length, 4);
});
