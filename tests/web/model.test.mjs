// The replay and blast radius model (web/lib/model.mjs, spec 09 §6.6): the point-in-time status rule, the knock-on at
// a time, the projection, the blast tallies in the CLI's order, and the greedy labels.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { statusAt, groupByTail, replayState, chainLabel, US_MAP, NE_INSET, continentalRows, blastModel, blastHeadline,
  codeTone, kmBetween, ringPoints, placeLabels, absMin } from '../../web/lib/model.mjs';

const leg = (id, tail, dep, extra = {}) => ({ leg_id: id, tail, carrier: 'OH', flight: id, origin: 'DCA', dest: 'PHL',
  sched_dep_utc: dep, dep_utc: null, cancelled: false, dep_delay: 0, ...extra });

test('statusAt: a cancellation is known at scheduled departure, a delay at actual departure', () => {
  const c = leg('1', 'T', '2026-09-21T14:00:00', { cancelled: true });
  assert.equal(statusAt(c, absMin('2026-09-21T13:59:00')), 'scheduled');
  assert.equal(statusAt(c, absMin('2026-09-21T14:00:00')), 'cancelled');
  const l = leg('2', 'T', '2026-09-21T14:00:00', { dep_utc: '2026-09-21T15:10:00', dep_delay: 70 });
  assert.equal(statusAt(l, absMin('2026-09-21T15:00:00')), 'scheduled');
  assert.equal(statusAt(l, absMin('2026-09-21T15:10:00')), 'late60');
  assert.equal(statusAt(leg('3', 'T', '2026-09-21T14:00:00', { dep_delay: 20 }), absMin('2026-09-21T15:00:00')), 'late15');
});

test('replayState: knock-on legs and chains on one tail', () => {
  const rows = [
    leg('a', 'N1', '2026-09-21T10:00:00', { cancelled: true }),
    leg('b', 'N1', '2026-09-21T12:00:00', { dep_delay: 70, dep_utc: '2026-09-21T13:10:00' }),
    leg('c', 'N1', '2026-09-21T15:00:00', { dep_delay: 20, dep_utc: '2026-09-21T15:20:00' }),
    leg('d', 'N2', '2026-09-21T11:00:00', { dep_delay: 5 }),
    leg('e', null, '2026-09-21T11:00:00', { cancelled: true }),
  ];
  const by = groupByTail(rows);
  assert.equal(by.has(null), false);
  const s = replayState(rows, by, absMin('2026-09-21T16:00:00'));
  assert.deepEqual([...s.knock.keys()], ['b', 'c']);
  assert.equal(s.knock.get('b').leg_id, 'a');
  assert.equal(s.chains.length, 1);
  assert.equal(s.chains[0].legs.length, 2);
  assert.deepEqual(s.tally, { cancelled: 2, late60: 1, late15: 1 });
  assert.equal(chainLabel(s.chains[0]), '2 hops on N1: OHa → OHb → OHc');
  const early = replayState(rows, by, absMin('2026-09-21T13:00:00'));
  assert.equal(early.knock.size, 0);   // b had not left yet
});

test('projection: the continental map and the Northeast inset hold their airports', () => {
  const phl = US_MAP(39.8719, -75.2411), sea = US_MAP(47.45, -122.31);
  assert.ok(phl.x > 700 && phl.x < 800 && phl.y > 180 && phl.y < 260);
  assert.ok(sea.x > 120 && sea.x < 210 && sea.y < 120);
  const ne = NE_INSET(39.8719, -75.2411);
  assert.ok(ne.x > 0 && ne.x < 320 && ne.y > 0 && ne.y < 240);
  const AP = new Map([['PHL', { lat: 39.87, lon: -75.24 }], ['HNL', { lat: 21.32, lon: -157.92 }], ['DCA', { lat: 38.85, lon: -77.04 }]]);
  const rows = [{ origin: 'PHL', dest: 'DCA' }, { origin: 'PHL', dest: 'HNL' }, { origin: 'PHL', dest: 'XXX' }];
  assert.deepEqual(continentalRows(rows, AP), [rows[0]]);
});

test('blastModel: the CLI order (departure, ties in statement order) and the tallies', () => {
  const row = {
    airports: [{ iata: 'TTN', km: 52 }, { iata: 'PHL', km: 0 }, { iata: 'ABE', km: 85 }],
    cancelled: [
      { leg_id: 'z', origin: 'EWR', sched_dep_utc: '2026-09-21T15:00:00', cancel_code: 'C', downstream: [
        { leg_id: 'd2', hops: 2, sched_dep_utc: '2026-09-21T19:00:00' }, { leg_id: 'd1', hops: 1, sched_dep_utc: '2026-09-21T17:00:00' }] },
      { leg_id: 'b', origin: 'PHL', sched_dep_utc: '2026-09-21T14:00:00', cancel_code: 'A', downstream: [] },
      { leg_id: 'a', origin: 'EWR', sched_dep_utc: '2026-09-21T14:00:00', cancel_code: 'C', downstream: [
        { leg_id: 'd3', hops: 1, sched_dep_utc: '2026-09-21T16:00:00' }] },
    ],
  };
  const m = blastModel(row);
  assert.deepEqual(m.airports.map((a) => a.iata), ['PHL', 'TTN', 'ABE']);
  assert.deepEqual(m.cancelled.map((c) => c.leg_id), ['b', 'a', 'z']);
  assert.deepEqual(m.cancelled[2].downstream.map((d) => d.leg_id), ['d1', 'd2']);
  assert.equal(m.downstream, 3);
  assert.deepEqual(m.byHops, [2, 1, 0, 0]);
  assert.deepEqual(m.busiest.map((b) => [b.iata, b.n]), [['EWR', 2], ['PHL', 1]]);
  assert.equal(blastHeadline(m, 'PHL', 300, '2026-09-21T14:00:00', '2026-09-21T18:00:00'),
    'PHL within 300 km: 3 airports; 3 departures cancelled 2026-09-21T14:00:00→2026-09-21T18:00:00');
  assert.equal(codeTone('A'), 'airline');
  assert.equal(codeTone('C'), 'outside');
});

test('the radius ring sits at its distance', () => {
  const c = { lat: 39.8719, lon: -75.2411 };
  assert.ok(Math.abs(kmBetween(c, { lat: 40.6925, lon: -74.1687 }) - 127) < 3);   // PHL-EWR
  for (const p of ringPoints(c, 300, 12)) assert.ok(Math.abs(kmBetween(c, p) - 300) < 0.01);
});

test('placeLabels: no two labels overlap, and a crowded one is skipped', () => {
  const items = [{ x: 100, y: 100, text: 'PHL' }, { x: 104, y: 100, text: 'EWR' }, { x: 102, y: 102, text: 'JFK' },
    { x: 101, y: 98, text: 'LGA' }, { x: 99, y: 101, text: 'TTN' }, { x: 103, y: 99, text: 'ABE' }];
  const out = placeLabels(items, 400, 300);
  for (let i = 0; i < out.length; i++) {
    for (let j = i + 1; j < out.length; j++) {
      const a = out[i], b = out[j];
      assert.ok(!(Math.abs(a.lx - b.lx) < 1 && Math.abs(a.ly - b.ly) < 1), `${a.text} and ${b.text} share a spot`);
    }
  }
  assert.ok(out.length < items.length);
  assert.equal(out[0].text, 'PHL');
});
