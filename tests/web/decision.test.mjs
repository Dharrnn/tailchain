// node --test tests/web/  — web/lib/decision.mjs must answer exactly as the Python CLI (spec 05 §4-§8, 13 §2).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { why, decisionChain, attribute, toPath, mins, minTurnFor, btsRuleRoot } from '../../web/lib/decision.mjs';

const here = new URL('.', import.meta.url);
const TABLE = JSON.parse(fs.readFileSync(new URL('../../web/data/min_turn.json', here), 'utf8'));
const { paths } = JSON.parse(fs.readFileSync(new URL('fixtures/why_paths.json', here), 'utf8'));
const answer = (id, table = TABLE) => decisionChain(why(id, paths[id], table));

test('minutes parse naive UTC, with or without seconds', () => {
  assert.equal(mins('2026-09-22T00:58:00') - mins('2026-09-21T23:58'), 60);
  assert.equal(mins('2000-01-01T00:00:00'), 0);
});

test('min-turn lookup: carrier x airport, else carrier, else global', () => {
  assert.equal(minTurnFor(TABLE, 'OH', 'DCA'), 40);
  assert.equal(minTurnFor(TABLE, 'OH', 'ALB'), 35);
  assert.equal(minTurnFor(TABLE, 'ZZ', 'ALB'), 51);
});

test('hero OH5376: NAS root 3 hops back, exact summary and hop table', () => {
  const res = why('2026-09-21:OH:5376:DCA', paths['2026-09-21:OH:5376:DCA'], TABLE);
  assert.equal(res.reason, 'NAS delay at RDU');
  const hops = res.path.slice(1).map((u) => [u.leg_id.slice(11), u.arr_delay, u.turn_gap_min, u.min_turn_min, u.slack_min, u.absorbed_min, u.passed_min]);
  assert.deepEqual(hops, [
    ['OH:5501:ALB', 168, 52, 40, 12, 12, 156], ['OH:5501:DCA', 193, 31, 35, -4, 0, 193],
    ['OH:5626:RDU', 202, 56, 40, 16, 16, 186], ['OH:5626:DCA', -20, 33, 35, -2, 0, 0],
    ['OH:5413:CLE', -17, 68, 40, 28, 0, 0], ['OH:5395:DCA', -17, 30, 33, -3, 0, 0]]);
  assert.deepEqual(res.path.map((u) => u.bts), ['agrees', 'agrees', 'agrees', 'agrees', 'none', 'none', 'none']);
  const d = decisionChain(res);
  assert.equal(d.decision, 'not_controllable');
  assert.equal(d.confidence, 'high');
  assert.equal(d.summary, 'OH5376 DCA→GRR arrived +140 min late; it started 3 flights back (8 h 51 min earlier, scheduled) on OH5626 RDU→DCA: an air-traffic (NAS) delay of 202 min, so it was not the airline\'s own delay (BTS: NAS).');
  assert.deepEqual(d.root, { leg_id: '2026-09-21:OH:5626:RDU', cause: 'NAS', minutes: 202, hops_back: 3, cancel_code: null, span_min: 531 });
  assert.deepEqual(d.chain.map((h) => [h.leg_id.slice(11), h.role, h.arr_delay, h.bts, h.passed_min]), [
    ['OH:5626:RDU', 'root', 202, 'agrees', 186], ['OH:5501:DCA', 'inherited', 193, 'agrees', 193],
    ['OH:5501:ALB', 'inherited', 168, 'agrees', 156], ['OH:5376:DCA', 'asked', 140, 'agrees', null]]);
  assert.equal(d.verify, '.venv/bin/python -m tailchain.cli why 2026-09-21:OH:5376:DCA --json');
  assert.equal(d.open, 'web/?leg=2026-09-21:OH:5376:DCA');
});

test('DL1018: carrier root 2 hops back, the airline\'s own', () => {
  const d = answer('2026-09-20:DL:1018:FLL');
  assert.equal(d.decision, 'controllable');
  assert.equal(d.confidence, 'high');
  assert.equal(d.summary, 'DL1018 FLL→RDU arrived +377 min late; it started 2 flights back (7 h 53 min earlier, scheduled) on DL1279 TPA→RDU: a carrier (airline) delay of 392 min, so it was the airline\'s own delay.');
  assert.equal(d.root.span_min, 473);
  assert.deepEqual(d.chain.map((h) => h.passed_min), [409, 400, null]);
});

test('DL3161: re-origination on an inherited hop is named, the root still decides', () => {
  const d = answer('2026-09-21:DL:3161:ATL');
  assert.equal(d.decision, 'not_controllable');
  assert.equal(d.confidence, 'high');
  assert.match(d.summary, /on DL1795 PHL→ATL: an air-traffic \(NAS\) delay of 61 min, so it was not the airline's own delay \(BTS: NAS\) \(\+85 min added on DL2799 BWI→ATL, BTS: NAS 74, carrier 8\) \(BTS also codes 36 min NAS delay on this flight itself\)\.$/);
  assert.equal(d.root.span_min, 714);
});

test('OH5626 RDU: its own root (hops 0)', () => {
  const d = answer('2026-09-21:OH:5626:RDU');
  assert.equal(d.decision, 'not_controllable');
  assert.match(d.summary, /it started on this flight itself: an air-traffic \(NAS\) delay of 202 min, /);
  assert.equal(d.root.span_min, 0);
  assert.deepEqual(d.chain.map((h) => h.role), ['asked']);
});

test('diverted, not late', () => {
  assert.equal(answer('2026-09-19:AA:1148:PHX').summary, 'AA1148 PHX→ORD was diverted: BTS records no arrival delay for it, nothing to explain.');
  const d = answer('2026-09-21:OH:5395:DCA');
  assert.equal(d.decision, 'not_late');
  assert.equal(d.summary, 'OH5395 DCA→CLE arrived -17 min: not late (under 15 min), nothing to explain.');
  assert.equal(answer('2026-09-21:OH:5626:DCA').decision, 'not_late');
});

test('untraceable: inbound under 15, and no earlier leg', () => {
  const y = answer('2026-09-21:YX:3459:IAD');
  assert.equal(y.decision, 'untraceable');
  assert.equal(y.confidence, 'low');
  assert.equal(y.end, 'inbound_uncoded');
  assert.equal(y.summary, 'YX3459 IAD→PWM arrived +178 min late; BTS codes 178 min of it late aircraft, but the inbound YX3522 PWM→IAD arrived -5 min (under 15 late), so the trace ends there and this data cannot say whether the airline caused it.');
  const a = answer('2026-09-21:AA:1008:DFW');
  assert.equal(a.end, 'no_link');
  assert.equal(a.summary, 'AA1008 DFW→ATL arrived +323 min late; BTS codes 287 min of it late aircraft, but no earlier leg on this aircraft is in the data, so the trace ends there and this data cannot say whether the airline caused it (BTS also codes 26 min NAS delay on this flight itself).');
});

test('cancelled anchor with a code and nothing upstream: its own root', () => {
  const d = answer('2026-09-19:AA:1873:SLC');
  assert.equal(d.decision, 'controllable');
  assert.equal(d.summary, 'AA1873 SLC→ORD was cancelled; it started on this flight itself: cancelled (BTS code A, carrier), so it was the airline\'s own delay.');
});

test('unknown leg', () => {
  const d = decisionChain(why('2026-09-21:ZZ:1:XXX', [], TABLE));
  assert.equal(d.summary, 'No leg 2026-09-21:ZZ:1:XXX in this store.');
  assert.equal(d.decision, 'untraceable');
});

// The 13 §2 fixture store, as why_late rows (dep/arr times are scheduled + delay; causes in minutes).
const L = (id, tail, route, dep, arr, dd, ad, cancelled = null, causes = {}) => {
  const [o, d] = route.split('→');
  const [date, carrier, flight] = id.split(':');
  const day = (t) => (t.length > 5 ? `2026-${t.slice(0, 5)}T${t.slice(6)}:00` : `2026-09-21T${t}:00`);
  const flown = cancelled == null;
  const z = (k) => (flown ? (causes[k] ?? 0) : null);
  return { leg_id: id, tail, carrier, flight, origin: o, dest: d, sched_dep_utc: day(dep), sched_arr_utc: day(arr),
    dep_delay: flown ? dd : null, arr_delay: flown ? ad : null, cancelled: !flown, cancel_code: cancelled, date,
    late_aircraft_min: z('la'), carrier_min: z('carrier'), weather_min: z('weather'), nas_min: z('nas'), security_min: z('security') };
};
const FX = [
  L('2026-09-20:AA:50:DFW', 'N123AA', 'DFW→ATL', '09-20 19:00', '09-20 22:00', 20, 35, null, { carrier: 35 }),
  L('2026-09-21:AA:300:ATL', 'N123AA', 'ATL→DCA', '05:00', '06:30', 0, -4),
  L('2026-09-21:AA:100:DCA', 'N123AA', 'DCA→PHL', '08:00', '09:00', null, null, 'C'),
  L('2026-09-21:AA:1234:PHL', 'N123AA', 'PHL→ORD', '10:00', '12:30', 150, 187, null, { la: 150, nas: 37 }),
  L('2026-09-21:UA:201:DTW', 'N555UA', 'DTW→ORD', '06:00', '07:30', 40, 60, null, { carrier: 60 }),
  L('2026-09-21:UA:202:ORD', 'N555UA', 'ORD→PHL', '08:45', '10:00', 35, 50, null, { carrier: 50 }),
  L('2026-09-21:UA:203:PHL', 'N555UA', 'PHL→DCA', '10:30', '11:30', 50, 55, null, { carrier: 55 }),
  L('2026-09-21:DL:301:ATL', 'N666DL', 'ATL→DTW', '06:00', '08:00', 0, 40, null, { carrier: 40 }),
  L('2026-09-21:DL:302:DTW', 'N666DL', 'DTW→ORD', '13:00', '14:30', 0, 0),
  L('2026-09-21:DL:303:ORD', 'N666DL', 'ORD→PHL', '16:00', '17:30', 0, 20, null, { carrier: 20 }),
  L('2026-09-21:AA:1121:BOS', 'N700AA', 'BOS→ORD', '06:00', '08:30', null, null, 'B'),
  L('2026-09-21:AA:1122:ORD', 'N700AA', 'ORD→SEA', '09:00', '11:30', 150, 150, null, { la: 150 }),
  L('2026-09-21:AA:1123:SEA', 'N700AA', 'SEA→DTW', '13:00', '15:00', 40, 137, null, { la: 110, carrier: 27 }),
  L('2026-09-21:AA:601:ATL', 'N801XX', 'ATL→PHL', '07:00', '09:00', null, null, 'C'),
  L('2026-09-21:AA:602:PHL', 'N801XX', 'PHL→DCA', '10:00', '10:40', 50, 38, null, { carrier: 38 }),
  L('2026-09-21:AA:603:DCA', 'N801XX', 'DCA→ATL', '11:20', '13:20', 0, 45, null, { carrier: 45 }),
  L('2026-09-21:AA:701:DTW', 'N802XX', 'DTW→ORD', '06:00', '07:00', 0, 5),
  L('2026-09-21:AA:702:ORD', 'N802XX', 'ORD→DTW', '09:00', '10:30', 0, 40, null, { la: 40 }),
  L('2026-09-21:AA:703:DTW', 'N802XX', 'DTW→PHL', '11:30', '12:30', 0, 30, null, { carrier: 30 }),
];
const fxPath = (id) => {
  const i = FX.findIndex((l) => l.leg_id === id);
  const out = [];
  for (let j = i, h = 0; j >= 0 && FX[j].tail === FX[i].tail && h <= 6; j--, h++) out.push({ ...FX[j], hops: h });
  return out;
};

test('fixture AA1234: rooted at the cancelled AA100 (C), not the airline', () => {
  const res = why('2026-09-21:AA:1234:PHL', fxPath('2026-09-21:AA:1234:PHL'), 50);
  assert.equal(res.reason, 'cancelled upstream (C)');
  const d = decisionChain(res);
  assert.equal(d.decision, 'not_controllable');
  assert.equal(d.confidence, 'high');
  assert.ok(d.summary.startsWith('AA1234 PHL→ORD arrived +187 min late; it started 1 flight back'));
  assert.equal(d.summary, 'AA1234 PHL→ORD arrived +187 min late; it started 1 flight back (4 h 30 min earlier, scheduled) on AA100 DCA→PHL: cancelled (BTS code C, NAS), so it was not the airline\'s own delay (BTS: NAS) (BTS also codes 37 min NAS delay on this flight itself).');
});

test('fixture AA50: 35 min absorbed by the 7 h turn; with min turn 400 it absorbs 20 and passes 15', () => {
  const p = toPath(fxPath('2026-09-21:AA:300:ATL'));
  attribute(p, 50);
  assert.deepEqual([p[1].absorbed_min, p[1].passed_min], [35, 0]);
  const q = toPath(fxPath('2026-09-21:AA:300:ATL'));
  attribute(q, 400);
  assert.deepEqual([q[1].absorbed_min, q[1].passed_min], [20, 15]);
});

test('fixture UA203: soft root UA201, hard root UA202: medium, needs judgment', () => {
  const res = why('2026-09-21:UA:203:PHL', fxPath('2026-09-21:UA:203:PHL'), TABLE);
  assert.equal(res.reason, 'carrier delay at DTW');
  assert.deepEqual([res.path[2].absorbed_min, res.path[2].passed_min], [21, 39]);
  const d = decisionChain(res);
  assert.equal(d.decision, 'controllable');
  assert.equal(d.confidence, 'medium');
  assert.equal(d.needs_judgment, true);
  assert.equal(d.rules.agree, false);
  assert.equal(d.rules.hard_root.leg_id, '2026-09-21:UA:202:ORD');
  const fixed = why('2026-09-21:UA:203:PHL', fxPath('2026-09-21:UA:203:PHL'), 50);
  assert.deepEqual([fixed.path[2].slack_min, fixed.path[2].absorbed_min, fixed.path[2].passed_min], [25, 25, 35]);
});

test('fixture DL303: upstream absorbed, its own carrier root (hops 0)', () => {
  const res = why('2026-09-21:DL:303:ORD', fxPath('2026-09-21:DL:303:ORD'), 50);
  assert.equal(res.root, null);
  const d = decisionChain(res);
  assert.equal(d.decision, 'controllable');
  assert.equal(d.root.hops_back, 0);
  assert.equal(d.root.cause, 'carrier');
});

test('fixture AA1123: rooted at the cancelled AA1121 (B), weather', () => {
  const res = why('2026-09-21:AA:1123:SEA', fxPath('2026-09-21:AA:1123:SEA'), 50);
  assert.equal(res.reason, 'cancelled upstream (B)');
  assert.equal(res.root.leg_id, '2026-09-21:AA:1121:BOS');
  assert.deepEqual([res.path[1].absorbed_min, res.path[1].passed_min], [40, 110]);
  assert.equal(decisionChain(res).decision, 'not_controllable');
});

test('fixture AA603: the cancellation is not blamed, BTS codes carrier on AA602', () => {
  const res = why('2026-09-21:AA:603:DCA', fxPath('2026-09-21:AA:603:DCA'), 50);
  assert.equal(res.reason, 'carrier delay at PHL');
});

test('fixture AA703: BTS disagrees with the root, untraceable', () => {
  const res = why('2026-09-21:AA:703:DTW', fxPath('2026-09-21:AA:703:DTW'), 50);
  assert.equal(res.reason, 'inferred; BTS coded late aircraft delay 40 min at ORD');
  assert.equal(decisionChain(res).decision, 'untraceable');
});

test('hard rule: nearest cancelled or own-coded upstream leg, else the furthest', () => {
  const p = toPath(fxPath('2026-09-21:AA:1123:SEA'));
  assert.equal(btsRuleRoot(p).leg_id, '2026-09-21:AA:1121:BOS');
});
