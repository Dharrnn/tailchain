// "What happens next?" (web/lib/next.mjs): the carry rule forward from the hero's root, the hub banks it reached, and
// the card numbers of spec 09 §3.5, on rows recorded from the live store (fixtures/next_rows.json: why_late hop 0,
// forward.cypher and bank.cypher for the two story roots).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { carry, forwardChain, forwardNumber, bankSummary, bankNumber, bankLine, laterWords, seedOf, foldedScale } from '../../web/lib/next.mjs';
import { makeWords } from '../../web/lib/answer.mjs';

const root = new URL('../../', import.meta.url);
const ROWS = JSON.parse(fs.readFileSync(new URL('tests/web/fixtures/next_rows.json', root), 'utf8'));
const TABLE = JSON.parse(fs.readFileSync(new URL('web/data/min_turn.json', root), 'utf8'));
const W = makeWords({ DCA: { tz: 'America/New_York' }, PHL: { tz: 'America/New_York' }, RDU: { tz: 'America/New_York' }, ALB: { tz: 'America/New_York' } });
const HERO_ROOT = '2026-09-21:OH:5626:RDU';

test('carry: the delay minus the slack beyond the minimum turn, never negative', () => {
  assert.equal(carry(206, 56, 40), 190);
  assert.equal(carry(190, 31, 35), 190);   // no slack: all of it carried
  assert.equal(carry(178, 519, 35), 0);
  assert.equal(carry(null, 30, 35), 0);
  assert.equal(carry(-10, 30, 35), 0);
});

test('the hero: three later flights carried it, up to 190 min; the night at Grand Rapids stops it', () => {
  const { seed, forward } = ROWS[HERO_ROOT];
  const fc = forwardChain(seed, forward, TABLE);
  assert.deepEqual(fc.legs.map((l) => [l.flight, l.carried, l.reached, l.stop]), [
    ['5501', 190, true, false], ['5501', 190, true, false], ['5376', 178, true, false],
    ['5310', 0, false, true], ['5343', 0, false, false], ['5347', 0, false, false]]);
  assert.equal(forwardNumber(fc), 'three later flights carried it, up to 190 min');
  // the instant is the root's actual departure, 21:28Z; the asked flight OH5376 (due 00:58Z) is 3 h 30 min ahead
  assert.equal(fc.at - fc.legs[2].ahead, fc.at - 210);
  assert.equal(fc.legs[0].ahead < 0, true);   // OH5501 DCA-ALB was already overdue
});

test('a seed that left under 15 min late carries nothing', () => {
  const { seed, forward } = ROWS[HERO_ROOT];
  const fc = forwardChain({ ...seed, dep_delay: 9 }, forward, TABLE);
  assert.equal(fc.nothing, true);
  assert.equal(forwardNumber(fc), 'nothing carried on');
  assert.ok(fc.legs.every((l) => !l.reached));
});

test('the hero bank card: 12 + 21 + 2 = 35 at Washington and Philadelphia (the 0-of-24 bank gets no line)', () => {
  const { bank } = ROWS[HERO_ROOT];
  const sum = bankSummary(bank, W.city);
  assert.deepEqual(sum.banks.map((b) => [b.hub, b.exposed, b.departures]), [['DCA', 12, 12], ['DCA', 21, 21], ['PHL', 2, 3]]);
  assert.equal(sum.all.length, 4);
  assert.equal(bankNumber(sum), '35 departures it could not connect to at Washington and Philadelphia');
  assert.match(bankLine(sum.banks[0], W), /^Landed at 6:50 pm: all 12 departures of the American Airlines 3:30 pm-4:28 pm Washington bank/);
  assert.match(bankLine(sum.banks[2], W), /2 of the 3 departures/);
  assert.equal(bankNumber(bankSummary([], W.city)), 'no connection made impossible at a hub');
});

test('later-flight words: flagged ahead, overdue, the stop and not reached', () => {
  const { seed, forward } = ROWS[HERO_ROOT];
  const fc = forwardChain(seed, forward, TABLE);
  const when = '5:28 pm (21:28Z)';
  assert.equal(laterWords(fc.legs[0], W, when).lead, 'Already overdue.');
  const yours = laterWords(fc.legs[2], W, when);
  assert.equal(yours.lead, 'Flagged 3 h 30 min ahead.');
  assert.match(yours.text, /52 min turn, 40-min minimum: 12 min of slack\./);
  assert.match(laterWords(fc.legs[3], W, when).text, /the delay stops here\.$/);
  assert.equal(laterWords(fc.legs[4], W, when).text, 'The carried delay did not reach it.');
});

test('seedOf: the root when there is one, else the asked flight', () => {
  const path = [{ leg_id: 'a' }, { leg_id: 'b' }];
  assert.equal(seedOf({ path }, { root: { leg_id: 'b' } }).leg_id, 'b');
  assert.equal(seedOf({ path }, { root: null }).leg_id, 'a');
});

test('foldedScale: a long idle stretch becomes a fixed break, flights keep their width', () => {
  const x = foldedScale([[0, 100], [120, 200], [1000, 1100]], 0, 344, { gapMin: 240, fold: 44 });
  assert.equal(x.folds.length, 1);
  assert.equal(x(0), 0);
  assert.equal(x(1100), 344);
  assert.equal(x(200), 200 * (300 / 300));      // 300 flown-or-short-gap minutes over 300 px
  assert.equal(x.folds[0].x, 222);
  assert.equal(x(600), 222);                    // inside the fold: its middle
});
