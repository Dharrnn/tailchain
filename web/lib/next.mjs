// "What happens next?" (spec 09 §3.5-§3.6, fwd and bank): the carry rule along the aircraft's later legs and the hub
// banks those legs land into. Pure: no DOM, testable in Node. The page draws it in web/forward.mjs.
import { mins, minTurnFor, LATE_MIN } from './decision.mjs';
import { dur, late, fl, countWord, nameOf } from './answer.mjs';

// What a leg arriving `lateArr` min late passes on to the next one: the delay minus the slack in the turn (the time on
// the ground beyond the learned minimum). The same rule as tailchain/counterfactual.py `carry`.
export function carry(lateArr, gapMin, mt) {
  const l = lateArr == null ? 0 : Math.max(0, lateArr);
  return Math.max(0, l - Math.max(0, gapMin - mt));
}

// The seed is where the forward walk starts: the answer's root when it has one, else the asked flight.
export function seedOf(res, d) {
  const id = d?.root?.leg_id ?? res.path[0].leg_id;
  return res.path.find((p) => p.leg_id === id) ?? res.path[0];
}

// The chain carried forward from the moment the seed left (`at`, the seed's actual departure): the seed's departure
// delay goes on to each later flight minus the slack in each turn, flying each leg to schedule. A flight is carried to
// while what reaches it is 15 min or more; the first turn that brings it under stops the chain; later flights are not
// reached. `rows` are forward.cypher's rows (nearest first). Each later flight gets `ahead`: minutes from `at` to its
// scheduled departure (negative: already overdue then).
export function forwardChain(seed, rows, table, opts = {}) {
  const threshold = opts.threshold ?? LATE_MIN;
  const legs = [...rows].sort((a, b) => a.hops - b.hops);
  const start = seed.cancelled || seed.dep_delay == null ? null : seed.dep_delay;
  const at = start == null ? null : mins(seed.sched_dep_utc) + start;
  const out = [];
  let prev = seed, lateIn = start != null && start >= threshold ? start : null, stopped = lateIn == null;
  for (const r of legs) {
    const gap = mins(r.sched_dep_utc) - mins(prev.sched_arr_utc);
    const mt = minTurnFor(table, r.carrier, r.origin);
    const slack = Math.max(0, gap - mt);
    const carried = stopped ? 0 : carry(lateIn, gap, mt);
    const reached = !stopped && carried >= threshold;
    const stop = !stopped && !reached;
    out.push({ ...r, gap, mt, slack, carried, reached, stop, ahead: at == null ? null : mins(r.sched_dep_utc) - at });
    if (stop) stopped = true;
    lateIn = reached ? carried : null;
    prev = r;
  }
  const carriedTo = out.filter((l) => l.reached);
  return { seed, start, at, legs: out, carriedTo: carriedTo.length, max: carriedTo.reduce((m, l) => Math.max(m, l.carried), 0),
    nothing: start == null || start < threshold };
}

// The fwd card's number (§3.5): "three later flights carried it, up to 190 min".
export function forwardNumber(fc) {
  if (fc.nothing || !fc.carriedTo) return 'nothing carried on';
  const n = fc.carriedTo;
  return `${countWord(n)} later flight${n === 1 ? '' : 's'} carried it, up to ${fc.max} min`;
}

const joinAnd = (xs) => (xs.length <= 1 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);

// bank.cypher's rows reduced to the card: the departures due out before each leg landed (+30 min), summed over the
// banks with any, and the hubs (in first-landing order) where it happened.
export function bankSummary(rows, city = (x) => x) {
  const hit = rows.filter((r) => r.exposed > 0);
  const hubs = [...new Set(hit.map((r) => r.hub))];
  const total = hit.reduce((s, r) => s + r.exposed, 0);
  return { total, hubs, banks: hit, cities: hubs.map(city), all: rows };
}

// The bank card's number (§3.5): "35 departures it could not connect to at Washington and Philadelphia".
export function bankNumber(sum) {
  if (!sum.total) return 'no connection made impossible at a hub';
  return `${sum.total.toLocaleString('en-US')} departure${sum.total === 1 ? '' : 's'} it could not connect to at ${joinAnd(sum.cities)}`;
}

// One leg's bank line (§3.6 fwd): "Landed at 6:50 pm: all 12 departures of the American Airlines 3:30-4:28 pm
// Washington bank ... were due out before it landed: no connection to them was possible." `yours`: the asked flight
// is among them.
export function bankLine(b, W, opts = {}) {
  const share = b.exposed === b.departures ? `all ${b.departures} departures` : `${b.exposed} of the ${b.departures} departures`;
  const when = b.in_utc ? `Landed at ${W.clock(b.in_utc, b.hub)}` : 'It never landed';
  const span = `${W.clock(b.first_utc, b.hub)}-${W.clock(b.last_utc, b.hub)}`;
  return `${when}: ${share} of the ${nameOf(b.carrier_name ?? b.carrier)} ${span} ${W.city(b.hub)} bank (the hub’s wave of connecting departures) were due out before it landed: no connection to them was possible${opts.yours ? ', yours among them' : ''}.`;
}

// The words of one later flight's column (§3.6 fwd), given the replay instant's words `when` ("5:28 pm (21:28Z)"):
// plain text; `lead` is the bold opening, when there is one.
export function laterWords(l, W, when) {
  const due = W.clock(l.sched_dep_utc, l.origin);
  const turn = `${l.gap} min turn, ${l.mt}-min minimum: ${l.slack ? `${l.slack} min of slack` : 'no slack'}.`;
  const what = l.cancelled ? 'cancelled' : late(l.dep_delay, 'left');
  if (l.reached) {
    const overdue = l.ahead != null && l.ahead <= 0;
    return {
      time: overdue ? `${fl(l)}, due out ${due}: already overdue at ${when}` : `${fl(l)}, due out ${due}, ${dur(l.ahead)} ahead`,
      fig: l.carried, figNote: 'min carried forward (forecast)',
      lead: overdue ? 'Already overdue.' : `Flagged ${dur(l.ahead)} ahead.`,
      text: overdue ? `At ${when} it should have left; the plane was still on its way. ${turn}`
        : `At ${when} it had not flown: outcome not known. ${turn}`,
      happened: what,
    };
  }
  return {
    time: `${fl(l)}, due out ${due}`,
    fig: null, figNote: null, lead: null,
    text: l.stop ? `${dur(l.gap)} on the ground at ${W.city(l.origin)}, ${l.mt}-min minimum turn: the delay stops here.`
      : 'The carried delay did not reach it.',
    happened: what,
  };
}

// A time axis for the forward chart that folds long idle stretches (a night on the ground) into a fixed `fold` px
// break, so the flights keep their width. `spans` are [start, end] minutes; returns x(m) mapping into [x0, x1], the
// folds as [{x, from, to}] and the visible stretches as [{from, to}] (for the ticks).
export function foldedScale(spans, x0, x1, opts = {}) {
  const gapMin = opts.gapMin ?? 240, fold = opts.fold ?? 44;
  const s = [...spans].sort((a, b) => a[0] - b[0]);
  const runs = [];
  for (const [a, b] of s) {
    const last = runs[runs.length - 1];
    if (last && a - last[1] <= gapMin) last[1] = Math.max(last[1], b);
    else runs.push([a, b]);
  }
  const minutes = runs.reduce((m, [a, b]) => m + (b - a), 0);
  const k = (x1 - x0 - fold * (runs.length - 1)) / Math.max(1, minutes);
  const starts = [];
  let x = x0;
  for (const [a, b] of runs) { starts.push(x); x += (b - a) * k + fold; }
  const fn = (m) => {
    let i = runs.findIndex(([, b]) => m <= b);
    if (i < 0) i = runs.length - 1;
    if (m < runs[i][0]) return i === 0 ? x0 : starts[i] - fold / 2;   // inside a fold: its middle
    return starts[i] + (m - runs[i][0]) * k;
  };
  fn.folds = runs.slice(1).map(([a], i) => ({ x: starts[i + 1] - fold / 2, from: runs[i][1], to: a }));
  fn.runs = runs.map(([a, b]) => ({ from: a, to: b }));
  return fn;
}
