// The graph card's model and layout, "Decided before", the codeshare note, "What this means for you" and the CLI's
// tail_break, as pure functions (web/lib/context.mjs, web/lib/decision.mjs). Rows are OH5376's, as the store returns them.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cardLegs, contextModel, layoutContext, spread, precedentGroups, precedentLines, marketedNote, forYou, DOT_DASHBOARD }
  from '../../web/lib/context.mjs';
import { tailBreak, tailBreakKind, tailBreakPhrase } from '../../web/lib/decision.mjs';
import { words, makeWords, rootMinutesText } from '../../web/lib/answer.mjs';

const leg = (hops, id, origin, dest, extra = {}) => ({ hops, leg_id: id, carrier: id.split(':')[1], flight: id.split(':')[2],
  origin, dest, tail: 'N613NN', arr_delay: 100, cancelled: false, ...extra });
const PATH = [
  leg(0, '2026-09-21:OH:5376:DCA', 'DCA', 'GRR', { arr_delay: 140 }),
  leg(1, '2026-09-21:OH:5501:ALB', 'ALB', 'DCA', { arr_delay: 168, turn_gap_min: 52, passed_min: 156 }),
  leg(2, '2026-09-21:OH:5501:DCA', 'DCA', 'ALB', { arr_delay: 193, turn_gap_min: 31, passed_min: 193 }),
  leg(3, '2026-09-21:OH:5626:RDU', 'RDU', 'DCA', { arr_delay: 202, turn_gap_min: 56, passed_min: 186 }),
  leg(4, '2026-09-21:OH:5626:DCA', 'DCA', 'RDU', { arr_delay: -20 }),
];
const RES = { leg_id: PATH[0].leg_id, found: true, path: PATH };
const D = { decision: 'not_controllable', root: { leg_id: '2026-09-21:OH:5626:RDU', cause: 'NAS', hops_back: 3 }, confidence: 'high' };
const ctx = (leg_id, rel, key, node = {}, overlap_min = null) => ({ leg_id, rel, key, overlap_min, node });
const ROWS = [
  ...PATH.slice(0, 4).map((l) => ctx(l.leg_id, 'FLOWN_BY', 'N613NN', { tail: 'N613NN' })),
  ...PATH.slice(0, 4).flatMap((l) => [ctx(l.leg_id, 'FROM', l.origin, { iata: l.origin }), ctx(l.leg_id, 'TO', l.dest, { iata: l.dest })]),
  ctx(PATH[0].leg_id, 'DEPARTS_IN', 'AA:DCA:2026-09-21:15', { carrier: 'AA', airport: 'DCA' }),
  ctx(PATH[1].leg_id, 'ARRIVES_IN', 'AA:DCA:2026-09-21:15', { carrier: 'AA', airport: 'DCA' }),
  ctx(PATH[2].leg_id, 'DEPARTS_IN', 'AA:DCA:2026-09-21:11', { carrier: 'AA', airport: 'DCA' }),
  ctx(PATH[3].leg_id, 'ARRIVES_IN', 'AA:DCA:2026-09-21:11', { carrier: 'AA', airport: 'DCA' }),
  ctx(PATH[3].leg_id, 'WAITED_DURING', '20260921-136', { id: '20260921-136', type: 'GS', ctl_element: 'DCA' }, 87),
  ctx(PATH[4].leg_id, 'FROM', 'DCA', { iata: 'DCA' }),   // a leg the card does not show
];
const DECISION = { decision_id: 'why:2026-09-21:OH:5376:DCA', tail: 'N613NN', verdict: 'not_controllable', cause: 'NAS', hops_back: 3,
  root_leg_id: '2026-09-21:OH:5626:RDU', root_airport: 'RDU', cites: [{ advisory: '20260921-136', overlap_min: 87 }] };

test('cardLegs: back to the root (oldest first); one inbound when untraceable; the leg alone when not late', () => {
  assert.deepEqual(cardLegs(RES, D).map((l) => l.hops), [3, 2, 1, 0]);
  assert.deepEqual(cardLegs(RES, { decision: 'untraceable', root: null }).map((l) => l.hops), [1, 0]);
  assert.deepEqual(cardLegs(RES, { decision: 'not_late', root: null }).map((l) => l.hops), [0]);
  assert.deepEqual(cardLegs({ path: [] }, D), []);
});

test('contextModel: the walk, its aircraft, airports, the asked leg\'s bank, the root\'s advisory and the Decision', () => {
  const m = contextModel({ res: RES, d: D, rows: ROWS, decision: DECISION });
  const kinds = (k) => m.nodes.filter((n) => n.kind === k).map((n) => n.id);
  assert.equal(kinds('Leg').length, 4);
  assert.deepEqual(kinds('Aircraft'), ['ac:N613NN']);
  assert.deepEqual(kinds('Airport').sort(), ['ap:ALB', 'ap:DCA', 'ap:GRR', 'ap:RDU']);
  assert.deepEqual(kinds('Bank'), ['bk:AA:DCA:2026-09-21:15']);        // only the bank the asked leg leaves in
  assert.deepEqual(kinds('Advisory'), ['adv:20260921-136']);
  const count = (t) => m.edges.filter((e) => e.type === t).length;
  assert.equal(count('NEXT_ON_TAIL'), 3);
  assert.equal(count('FLOWN_BY'), 4);
  assert.equal(m.edges.filter((e) => e.to === 'ap:DCA').length, 4);   // the branching: DCA links every leg
  assert.equal(count('DEPARTS_IN') + count('ARRIVES_IN'), 2);
  const wd = m.edges.find((e) => e.type === 'WAITED_DURING');
  assert.equal(wd.overlap, 87);
  assert.equal(wd.from, '2026-09-21:OH:5626:RDU');
  const dec = m.nodes.find((n) => n.kind === 'Decision');
  assert.equal(dec.live, true);
  assert.deepEqual(m.edges.filter((e) => e.from === dec.id).map((e) => [e.type, e.to]),
    [['ABOUT', '2026-09-21:OH:5376:DCA'], ['ROOTED_AT', '2026-09-21:OH:5626:RDU']]);
  const ids = new Set(m.nodes.map((n) => n.id));
  for (const e of m.edges) assert.ok(ids.has(e.from) && ids.has(e.to), `${e.type} ${e.from} -> ${e.to}`);
});

test('contextModel: without the stored Decision the node comes from the page\'s decision, provisional; none when not late', () => {
  const m = contextModel({ res: RES, d: D, rows: [] });
  const dec = m.nodes.find((n) => n.kind === 'Decision');
  assert.equal(dec.live, false);
  assert.equal(dec.props.verdict, 'not_controllable');
  assert.equal(m.nodes.filter((n) => n.kind === 'Leg').length, 4);
  const ok = contextModel({ res: RES, d: { decision: 'not_late', root: null }, rows: ROWS });
  assert.equal(ok.nodes.some((n) => n.kind === 'Decision'), false);
});

test('spread: keeps order, keeps the gap, stays inside the bounds', () => {
  const pos = spread([{ want: 50, size: 40 }, { want: 52, size: 40 }, { want: 300, size: 60 }], 0, 320, 10);
  assert.ok(pos[1] >= pos[0] + 50);
  assert.ok(pos[2] + 60 <= 320);
  assert.ok(pos.every((p) => p >= 0));
});

const overlaps = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
function checkLayout(L, width) {
  assert.ok(L.width >= width);
  for (const n of L.nodes) {
    assert.ok(n.x >= 0 && n.x + n.w <= L.width + 0.5, `${n.id} x ${n.x}..${n.x + n.w} in ${L.width}`);
    assert.ok(Number.isFinite(n.y) && n.y >= 0 && n.y + n.h <= L.height, `${n.id} y`);
  }
  for (let i = 0; i < L.nodes.length; i++) for (let j = i + 1; j < L.nodes.length; j++)
    assert.ok(!overlaps(L.nodes[i], L.nodes[j]), `${L.nodes[i].id} overlaps ${L.nodes[j].id}`);
  const legs = L.nodes.filter((n) => n.kind === 'Leg').sort((a, b) => a.order - b.order);
  if (!L.narrow) for (let i = 1; i < legs.length; i++) assert.ok(legs[i].x - (legs[i - 1].x + legs[i - 1].w) >= 110, 'room for the turn labels');
}
for (const width of [1216, 900, 320]) {
  test(`layoutContext at ${width}px: every node inside the drawing, no two nodes overlap, room for the turn labels`, () => {
    const L = layoutContext(contextModel({ res: RES, d: D, rows: ROWS, decision: DECISION }), width, { labelOf: () => 'Grand Rapids' });
    assert.equal(L.narrow, width < 640);
    checkLayout(L, width);
  });
}

test('layoutContext: a six-hop walk keeps the wide layout on a desktop (the SVG scales down), the column on a phone', () => {
  const path = Array.from({ length: 7 }, (_, i) => leg(i, `2026-09-20:WN:${100 + i}:X${i}`, `A${i + 1}`, `A${i}`, { turn_gap_min: 40, passed_min: 30 }));
  const d = { decision: 'not_controllable', root: { leg_id: path[6].leg_id, cause: 'NAS', hops_back: 6 } };
  const rows = path.flatMap((l) => [ctx(l.leg_id, 'FROM', l.origin, { iata: l.origin }), ctx(l.leg_id, 'TO', l.dest, { iata: l.dest }),
    ctx(l.leg_id, 'FLOWN_BY', 'N1', { tail: 'N1' })]);
  const m = contextModel({ res: { path }, d, rows });
  const wide = layoutContext(m, 1216, { labelOf: () => 'Somewhere' });
  assert.equal(wide.narrow, false);
  assert.ok(wide.width > 1216);
  checkLayout(wide, 1216);
  const phone = layoutContext(m, 320);
  assert.equal(phone.narrow, true);
  checkLayout(phone, 320);
});

const prow = (by, key, verdict, cause, leg_id, at) => ({ by, key, decision_id: `why:${leg_id}`, leg_id, verdict, cause,
  root_leg_id: null, root_airport: 'RDU', hops_back: 1, at });
const PREC = [
  prow('advisory', '20260921-136', 'not_controllable', 'NAS', '2026-09-21:DL:1633:DTW', '2026-09-22T00:15:00'),
  prow('root_airport', 'RDU', 'not_controllable', 'NAS', '2026-09-21:AA:1:RDU', '2026-09-21T20:00:00'),
  prow('root_airport', 'RDU', 'controllable', 'carrier', '2026-09-21:AA:2:RDU', '2026-09-21T19:00:00'),
  prow('root_airport', 'RDU', 'not_controllable', 'NAS', '2026-09-20:AA:3:RDU', '2026-09-20T19:00:00'),
  prow('tail', 'N613NN', 'untraceable', null, '2026-09-20:OH:9:DCA', '2026-09-20T10:00:00'),
];

test('precedentGroups: tailchain/mcp.py precedent_groups, ported (root airport, same cause, each cited advisory, tail)', () => {
  const g = precedentGroups(DECISION, PREC, 2);
  assert.deepEqual(g.map((x) => [x.by, x.key, x.total]), [['root_airport', 'RDU', 3], ['same_cause', 'NAS at RDU', 2],
    ['advisory', '20260921-136', 1], ['tail', 'N613NN', 1]]);
  assert.deepEqual(g[0].verdicts, { controllable: 1, not_controllable: 2 });
  assert.equal(g[0].decisions.length, 2);
  assert.deepEqual(Object.keys(g[0].decisions[0]), ['decision_id', 'leg_id', 'verdict', 'cause', 'root_leg_id', 'root_airport', 'hops_back', 'at']);
});

test('precedentLines: TailChain decided (derived), the largest verdict first, never "BTS says"', () => {
  const city = (c) => ({ RDU: 'Raleigh' }[c] ?? c);
  const lines = precedentLines(precedentGroups(DECISION, PREC, 3), city, () => 'FAA ground stop');
  assert.deepEqual(lines.map((l) => l.text), [
    "TailChain has decided 3 earlier delays traced to Raleigh: 2 not the airline's, 1 the airline's",
    '2 were air traffic at Raleigh',
    '1 cite the same FAA ground stop',
    "1 earlier decision about this plane, N613NN: 1 can't tell",
  ]);
  assert.equal(lines[0].decisions[0].leg_id, '2026-09-21:AA:1:RDU');
  assert.ok(lines.every((l) => !/BTS says/.test(l.text)));
  assert.deepEqual(precedentLines([{ by: 'tail', key: 'N1', total: 0, verdicts: {}, decisions: [] }]), []);
});

test('marketedNote: the CLI\'s codeshare sentence (tailchain/graph.py marketed_note)', () => {
  const n = marketedNote('aa', '5376', { leg_id: '2026-09-21:OH:5376:DCA', operating: 'OH5376', marketing_name: 'American Airlines Inc.',
    operating_name: 'PSA Airlines Inc.' });
  assert.equal(n.text, 'AA5376 is sold by American Airlines (AA) and operated by PSA Airlines (OH) as OH5376');
  assert.equal(n.flight, 'AA5376');
  assert.equal(marketedNote('UA', 3459, { leg_id: 'x', operating: 'YX3459', marketing_name: 'United Air Lines Inc.', operating_name: 'Republic Airline' }).text,
    'UA3459 is sold by United Air Lines (UA) and operated by Republic Airline (YX) as YX3459');
  assert.equal(marketedNote('AA', 5376, { leg_id: 'x', operating: 'OH5376', marketing_name: null, operating_name: null }).text,
    'AA5376 is sold by AA and operated by OH as OH5376');
});

test('forYou: the DOT dashboard for the airline\'s own delays only; nothing owed; nothing when not late', () => {
  const a = forYou('controllable');
  assert.equal(a.link.href, DOT_DASHBOARD);
  assert.equal(DOT_DASHBOARD, 'https://www.transportation.gov/airconsumer/airline-customer-service-dashboard');
  assert.match(a.text, /^This delay was the airline’s own\./);
  assert.equal(forYou('not_controllable').text, 'Air traffic, weather and security delays are outside the airline’s control under DOT’s definitions.');
  assert.equal(forYou('not_controllable').link, undefined);
  assert.equal(forYou('untraceable').text, 'The data cannot tell whose delay this was.');
  assert.equal(forYou('not_late'), null);
  for (const v of ['controllable', 'not_controllable', 'untraceable']) assert.doesNotMatch(forYou(v).text, /owe|entitled|compensat|refund/i);
});

test('tailBreak: a no_link trace names the tail\'s previous, unlinked leg, exactly as tailchain/cli.py does', () => {
  const res = { leg_id: '2026-09-21:AA:1008:DFW', reason: 'no upstream cause: no earlier leg on this aircraft',
    path: [{ leg_id: '2026-09-21:AA:1008:DFW', origin: 'DFW', tail: 'N935NN' }] };
  const d = { end: 'no_link', summary: 'AA1008 DFW→ATL arrived +323 min late; BTS codes 287 min of it late aircraft, but no earlier leg on this aircraft is in the data, so the trace ends there.' };
  const prev = { leg_id: '2026-09-21:AA:2187:DFW', carrier: 'AA', flight: '2187', origin: 'DFW', dest: 'TUS' };
  const out = tailBreak(d, res, prev);
  assert.equal(out.d.end, 'tail_break');
  assert.equal(out.d.summary, 'AA1008 DFW→ATL arrived +323 min late; BTS codes 287 min of it late aircraft, but this aircraft\'s previous leg in the data, AA2187 DFW→TUS (2026-09-21:AA:2187:DFW), does not connect to DFW (an aircraft swap or a conflicting tail record), so the trace ends there.');
  assert.match(out.res.reason, /AA2187 DFW→TUS/);
  assert.equal(d.end, 'no_link');                         // the inputs are not changed
  assert.equal(tailBreak(d, res, null).d, d);               // no previous leg: still no_link
  assert.equal(tailBreak({ ...d, end: 'inbound_uncoded' }, res, prev).d.end, 'inbound_uncoded');
});

test('tailBreak: a previous leg that lands at this airport after this flight leaves is an overlapping schedule (tailchain/cli.py)', () => {
  const anchor = { leg_id: '2026-09-21:OH:5470:CLT', carrier: 'OH', flight: 5470, origin: 'CLT', dest: 'ATW', tail: 'N1', sched_dep_utc: '2026-09-21T19:30:00' };
  const res = { leg_id: anchor.leg_id, reason: 'no upstream cause: no earlier leg on this aircraft', path: [anchor] };
  const d = { end: 'no_link', summary: 'OH5470 CLT→ATW arrived +85 min late; BTS codes 78 min of it late aircraft, but no earlier leg on this aircraft is in the data, so the trace ends there.' };
  const prev = { leg_id: '2026-09-21:OH:5144:RIC', carrier: 'OH', flight: 5144, origin: 'RIC', dest: 'CLT', sched_arr_utc: '2026-09-21T20:29:00', sched_dep_utc: '2026-09-21T19:15:00' };
  const out = tailBreak(d, res, prev);
  assert.equal(out.d.end, 'tail_break');
  assert.equal(out.d.summary, "OH5470 CLT→ATW arrived +85 min late; BTS codes 78 min of it late aircraft, but this aircraft's previous leg in the data, OH5144 RIC→CLT (2026-09-21:OH:5144:RIC), is scheduled to land at CLT at 20:29Z, after this flight's 19:30Z departure (an aircraft swap or overlapping schedule records), so the trace ends there.");
  assert.equal(tailBreakKind(prev, anchor), 'overlap');
  // more than 24 h before: outside the linking window; another airport: the old sentence
  const stale = { ...prev, sched_arr_utc: '2026-09-19T18:00:00' };
  assert.equal(tailBreakKind(stale, anchor), 'stale');
  assert.match(tailBreakPhrase(stale, anchor), /is scheduled to land at CLT at 18:00Z on 2026-09-19, more than 24 h before this flight's 19:30Z departure \(outside the 24 h window in which legs are linked\)$/);
  assert.equal(tailBreakKind({ ...prev, dest: 'DCA' }, anchor), 'elsewhere');
  assert.match(tailBreakPhrase({ ...prev, dest: 'DCA' }, anchor), /does not connect to CLT \(an aircraft swap or a conflicting tail record\)$/);
  // the page's sub-line says the same, in cities
  const x = words({ decision: 'untraceable', end: 'tail_break', root: null, chain: [] }, res, makeWords({}), { tailPrev: prev });
  assert.equal(x.sub, "This plane's previous flight in the data, OH5144 Richmond to Charlotte, is scheduled to land at Charlotte at 20:29Z, after this flight's 19:30Z departure (an aircraft swap or overlapping schedule records), so the trace ends there.");
});

test('rootMinutesText: a root card says how many of its late minutes are its own cause\'s (DL1279, OH5626)', () => {
  const dl1279 = { leg_id: '2026-09-20:DL:1279:TPA', arr_delay: 409, carrier_min: 392, nas_min: 17, weather_min: 0, late_aircraft_min: 0, security_min: 0, cancelled: false };
  assert.equal(rootMinutesText(dl1279, 'carrier'), '392 of its 409 late minutes are carrier-coded (the rest: air traffic 17 min)');
  const oh5626 = { leg_id: '2026-09-21:OH:5626:RDU', arr_delay: 202, carrier_min: 0, nas_min: 202, weather_min: 0, late_aircraft_min: 0, security_min: 0, cancelled: false };
  assert.equal(rootMinutesText(oh5626, 'NAS'), 'all 202 of its late minutes are NAS-coded');
  assert.equal(rootMinutesText({ ...dl1279, cancelled: true, arr_delay: null }, 'carrier'), null);   // a cancelled root keeps its own line
  assert.equal(rootMinutesText(dl1279, 'unknown'), null);
  assert.equal(rootMinutesText({ ...dl1279, carrier_min: 0 }, 'carrier'), null);
});
