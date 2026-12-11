// The page's words for an answer (spec 09 §3.3-§3.9): headline, cause badge, the advisory clause, the BTS line,
// the subject and meta lines, the plane's-day strip and the Back panel's columns. Pure: no DOM, testable in Node.
import { mins, tailBreakKind } from './decision.mjs';

const CITY_LIST = 'ORD Chicago;MDW Chicago;DEN Denver;DFW Dallas-Fort Worth;DAL Dallas;ATL Atlanta;LAX Los Angeles;SEA Seattle;CLT Charlotte;PHX Phoenix;LAS Las Vegas;SFO San Francisco;BOS Boston;MCO Orlando;DCA Washington;IAD Washington Dulles;BWI Baltimore;LGA New York LaGuardia;JFK New York JFK;EWR Newark;MSP Minneapolis;DTW Detroit;SLC Salt Lake City;IAH Houston;HOU Houston Hobby;PHL Philadelphia;BNA Nashville;SAN San Diego;MIA Miami;AUS Austin;PDX Portland;FLL Fort Lauderdale;TPA Tampa;STL St. Louis;SMF Sacramento;RDU Raleigh;MCI Kansas City;HNL Honolulu;CMH Columbus;IND Indianapolis;SNA Santa Ana;SJC San Jose;PIT Pittsburgh;CLE Cleveland;MSY New Orleans;SAT San Antonio;CVG Cincinnati;OAK Oakland;MKE Milwaukee;BUR Burbank;JAX Jacksonville;OMA Omaha;BOI Boise;ABQ Albuquerque;MEM Memphis;SJU San Juan;CHS Charleston;SDF Louisville;OKC Oklahoma City;RNO Reno;PBI West Palm Beach;BUF Buffalo;RSW Fort Myers;BDL Hartford;ANC Anchorage;ORF Norfolk;RIC Richmond;GRR Grand Rapids;SAV Savannah;TUS Tucson;TUL Tulsa;ELP El Paso;TYS Knoxville;PVD Providence;DSM Des Moines;PWM Portland, Maine;MSN Madison;LIT Little Rock;ALB Albany;SYR Syracuse;ROC Rochester;GSO Greensboro;GSP Greenville;CAE Columbia;MYR Myrtle Beach;HPN White Plains;LEX Lexington;ICT Wichita;DAY Dayton;CAK Akron;LGB Long Beach;GUM Guam;DLH Duluth;BHM Birmingham';
export const CITY = Object.fromEntries(CITY_LIST.split(';').map((e) => [e.slice(0, 3), e.slice(4)]));

export const WORD = ['zero', 'one', 'two', 'three', 'four', 'five', 'six'];
export const countWord = (n) => (n >= 0 && n < WORD.length ? WORD[n] : String(n));

// Context the words need: airports {iata: {name, tz}}.
export function makeWords(airports = {}) {
  const tzOf = (code) => airports[code]?.tz || 'America/New_York';
  const city = (code) => {
    if (CITY[code]) return CITY[code];
    const n = airports[code]?.name;
    if (n) return n.replace(/ (International|Intercontinental|Regional|Municipal|National|Airport|Field|Jetport|Air Terminal).*$/, '');
    return code;
  };
  const asDate = (iso) => new Date(Date.UTC(...String(iso).match(/\d+/g).slice(0, 5).map((v, i) => (i === 1 ? +v - 1 : +v))));
  const clock = (iso, code, opts = {}) => {
    if (iso == null) return '';
    const s = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit', timeZone: tzOf(code) }).format(asDate(iso));
    const out = s.replace(/\s?([AP])M$/, (_, x) => ` ${x.toLowerCase()}m`).replace(/ /g, ' ');
    return opts.dropZero ? out.replace(':00', '') : out;
  };
  const zone = (iso, code) => new Intl.DateTimeFormat('en-US', { timeZoneName: 'short', timeZone: tzOf(code) })
    .formatToParts(asDate(iso)).find((p) => p.type === 'timeZoneName')?.value ?? '';
  const zulu = (iso) => (iso == null ? '' : `${String(iso).slice(11, 16)}Z`);
  const dayOf = (iso, code) => new Intl.DateTimeFormat('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: tzOf(code) })
    .format(asDate(iso)).replace('Sept', 'Sep').replace(',', '');
  const addMin = (iso, m) => (iso == null || m == null ? null : new Date(asDate(iso).getTime() + m * 60000).toISOString().slice(0, 19));
  return { city, clock, zone, zulu, dayOf, addMin, tzOf };
}

export const dur = (m) => {
  m = Math.round(Math.abs(m));
  const h = Math.floor(m / 60), r = m % 60;
  return h && r ? `${h} h ${r} min` : h ? `${h} h` : `${r} min`;
};
export const late = (m, verb) => (m == null ? (verb === 'left' ? 'no departure recorded' : 'no arrival recorded')
  : m >= 15 ? `${verb} ${dur(m)} late` : m < 0 ? `${verb} ${dur(m)} early` : `${verb} on time`);
export const signed = (n) => (n == null ? '' : n >= 0 ? `+${n}` : `${n}`);
export const fl = (leg) => `${leg.carrier}${leg.flight}`;

const BTS_LABELS = [['carrier_min', "the airline's own"], ['nas_min', 'air traffic'], ['weather_min', 'weather'],
  ['security_min', 'security'], ['late_aircraft_min', 'late-arriving aircraft']];
export function btsText(leg) {
  const xs = BTS_LABELS.map(([k, lab], i) => [leg[k] ?? 0, lab, i]).filter(([v]) => v > 0)
    .sort((a, b) => b[0] - a[0] || a[2] - b[2]);
  return xs.length ? xs.map(([v, lab]) => `${lab} ${v} min`).join(', ') : 'no cause minutes';
}

// A root's own minutes against its late minutes, in BTS's cause names: "392 of its 409 late minutes are carrier-coded
// (the rest: air traffic 17 min)". Null when the root is cancelled, diverted or has none of that cause's minutes.
const CAUSE_FIELD = { carrier: ['carrier_min', 'carrier'], NAS: ['nas_min', 'NAS'], weather: ['weather_min', 'weather'],
  security: ['security_min', 'security'] };
export function rootMinutesText(leg, cause) {
  const f = CAUSE_FIELD[cause];
  const n = leg?.arr_delay, own = f ? leg[f[0]] : null;
  if (!f || leg.cancelled || n == null || own == null || own <= 0 || own > n) return null;
  const rest = btsText({ ...leg, [f[0]]: 0 });
  return `${own === n ? `all ${n} of its late minutes are` : `${own} of its ${n} late minutes are`} ${f[1]}-coded`
    + (rest === 'no cause minutes' ? '' : ` (the rest: ${rest})`);
}

// The root's cause in words.
export const CAUSE_WORDS = {
  NAS: { badge: 'Air traffic, not the airline', adj: 'air-traffic', label: 'Air traffic', card: 'air traffic' },
  weather: { badge: 'Weather, not the airline', adj: 'weather', label: 'Weather', card: 'weather' },
  security: { badge: 'Security, not the airline', adj: 'security', label: 'Security', card: 'security' },
  carrier: { badge: 'The airline’s own delay', adj: 'its own', label: 'The airline’s own delay', card: "the airline's own" },
  unknown: { badge: 'Can’t tell from the record', adj: 'unconfirmed', label: 'A cause BTS cannot confirm', card: 'cause unconfirmed' },
};

export const toneOf = (decision) => ({ controllable: 'airline', not_controllable: 'outside', untraceable: 'unknown', not_late: 'ok' }[decision] ?? 'unknown');

const whereWords = (k) => (k === 0 ? 'on this flight itself' : k === 1 ? 'one flight earlier' : `${countWord(k)} flights earlier`);
export const backWords = (k) => (k === 1 ? 'one flight back' : `${countWord(k)} flights back`);

// Pick the advisory to cite: in scope first, then the longest overlap with the wait, then the earliest.
export function pickAdvisory(rows, root) {
  if (!rows?.length || !root) return null;
  const s0 = mins(root.sched_dep_utc), s1 = mins(rows[0].dep_utc ?? root.sched_dep_utc);
  const ov = (r) => Math.max(0, Math.min(mins(r.end_utc), s1) - Math.max(mins(r.start_utc), s0));
  const scored = rows.map((r) => ({ ...r, overlap: ov(r) }))
    .sort((a, b) => (b.origin_in_scope - a.origin_in_scope) || (b.overlap - a.overlap) || (a.start_utc < b.start_utc ? -1 : 1));
  return scored[0];
}
export const programWord = (type) => (type === 'GDP' ? 'ground delay program' : 'ground stop');

// The answer card's lines. `d` = decision_chain(...), `res` = why(...), `ctx` = {advisory, root leg}.
export function words(d, res, W, ctx = {}) {
  const anchor = res.path?.[0];
  const out = { tone: toneOf(d.decision), badge: '', headline: '', sub: null, advisory: null, bts: null, subject: '', meta: '' };
  if (!anchor) {
    out.headline = 'No such flight in this data.';
    return out;
  }
  const root = d.root ? res.path.find((p) => p.leg_id === d.root.leg_id) : null;
  if (d.decision === 'not_late') {
    out.badge = 'Not late';
    out.headline = 'Not late.';
    out.sub = `${fl(anchor)} ${anchor.arr_delay == null ? 'no arrival recorded' : late(anchor.arr_delay, 'arrived')}; there is nothing to explain.`;
  } else if (d.decision === 'untraceable') {
    out.badge = CAUSE_WORDS.unknown.badge;
    out.headline = "Can't tell from this data.";
    const inb = res.path[1];
    if (root && d.root.hops_back > 0 && !root.cancelled) {
      out.sub = `The delay goes back ${whereWords(d.root.hops_back)} to ${fl(root)} from ${W.city(root.origin)}, which BTS also files as late-arriving aircraft, so the trace stops short of where it started.`;
    } else if (d.end === 'inbound_uncoded' && inb) {
      out.sub = `The plane came in from ${W.city(inb.origin)} as ${fl(inb)}, which ${inb.arr_delay > 0 ? `arrived ${inb.arr_delay} min late` : 'arrived on time'}, so there is nothing upstream to follow.`;
    } else if (d.end === 'inbound_cancelled' && inb) {
      out.sub = `The flight that should have brought the plane, ${fl(inb)} from ${W.city(inb.origin)}, was cancelled, and the rule does not blame a cancellation.`;
    } else if (d.end === 'inbound_diverted' && inb) {
      out.sub = `The flight that should have brought the plane, ${fl(inb)} from ${W.city(inb.origin)}, diverted, so it has no arrival to follow.`;
    } else if (d.end === 'absorbed_by_turn' && inb) {
      out.sub = `The inbound ${fl(inb)}'s delay was absorbed on the ground before this flight, so it did not carry this one.`;
    } else if (d.end === 'tail_break' && ctx.tailPrev) {
      const p = ctx.tailPrev;
      const kind = tailBreakKind(p, anchor);
      const prevName = `This plane's previous flight in the data, ${fl(p)} ${W.city(p.origin)} to ${W.city(p.dest)}`;
      out.sub = kind === 'overlap'
        ? `${prevName}, is scheduled to land at ${W.city(anchor.origin)} at ${W.zulu(p.sched_arr_utc)}, after this flight's ${W.zulu(anchor.sched_dep_utc)} departure (an aircraft swap or overlapping schedule records), so the trace ends there.`
        : kind === 'stale'
          ? `${prevName}, is scheduled to land at ${W.city(anchor.origin)} more than 24 h before this flight leaves (outside the 24 h window in which legs are linked), so the trace ends there.`
          : `${prevName}, does not connect to ${W.city(anchor.origin)} (an aircraft swap or a conflicting tail record), so the trace ends there.`;
    } else {
      out.sub = 'No earlier flight of this aircraft is in the data.';
    }
  } else {
    const cw = CAUSE_WORDS[d.root.cause] ?? CAUSE_WORDS.unknown;
    const who = d.decision === 'controllable' ? 'The airline' : 'Not the airline';
    out.badge = cw.badge;
    const k = d.root.hops_back;
    if (root?.cancelled && k > 0) {
      out.headline = `${who}: the flight that should have brought the plane, ${fl(root)} from ${W.city(root.origin)}, was cancelled ${whereWords(k)}.`;
      const cc = { A: "the airline's own", B: 'weather', C: 'air traffic', D: 'security' }[root.cancel_code] ?? 'without a cause';
      out.sub = `BTS codes the cancellation ${cc}.`;
    } else {
      const at = W.city((root ?? anchor).origin);
      out.headline = d.decision === 'controllable'
        ? `The airline: its own delay at ${at}, ${whereWords(k)}.`
        : `Not the airline: ${cw.adj} delay at ${at}, ${whereWords(k)}.`;
    }
    const adv = ctx.advisory;
    if (d.decision === 'not_controllable' && root && !root.cancelled && adv) {
      const advTz = adv.airport;
      const n = adv.overlap;
      out.advisory = `An FAA ${programWord(adv.type)} for ${W.city(adv.airport)} (${W.clock(adv.start_utc, advTz)}-${W.clock(adv.end_utc, advTz)}) was in force `
        + (n > 0 && root.dep_delay != null
          ? `for ${n} of the ${root.dep_delay} minutes it waited: due out ${W.clock(root.sched_dep_utc, root.origin)}, it left at ${W.clock(W.addMin(root.sched_dep_utc, root.dep_delay), root.origin)}.`
          : 'while it waited.');
    }
  }
  if (!anchor.cancelled && anchor.arr_delay != null && anchor.arr_delay >= 15) {
    const la = anchor.late_aircraft_min ?? 0, n = anchor.arr_delay;
    out.bts = la >= n ? `BTS files all ${n} of its late minutes as “late-arriving aircraft”.`
      : la > 0 ? `BTS files ${la} of its ${n} late minutes as “late-arriving aircraft”.`
        : `BTS files its ${n} late minutes as ${btsText(anchor)}, none as “late-arriving aircraft”.`;
  }
  out.subject = `${fl(anchor)} ${W.city(anchor.origin)} to ${W.city(anchor.dest)}, ${W.dayOf(anchor.sched_dep_utc, anchor.origin)}, due out ${W.clock(anchor.sched_dep_utc, anchor.origin)}, `
    + (anchor.cancelled ? 'cancelled.' : `${late(anchor.dep_delay, 'left')}.`);
  out.meta = `${fl(anchor)} ${anchor.origin}→${anchor.dest}, ${String(anchor.leg_id).slice(0, 10)}, tail ${anchor.tail ?? 'unknown'}`;
  return out;
}

// "Back to where it started" button number (09 §3.5, with the §3.11 Fix: the program noun by type).
export function backNumber(d, advisory) {
  const k = d.root ? d.root.hops_back : -1;
  if (k > 0) return backWords(k) + (d.decision === 'not_controllable' && advisory ? `, an FAA ${programWord(advisory.type)} in force` : '');
  if (k === 0) return 'started on this flight';
  return d.decision === 'untraceable' && d.end !== 'no_link' ? 'the trace ends one flight back' : 'no earlier flight';
}

// The Back panel's turn line for upstream leg u (the turn after it, at u's destination).
export function turnLine(u, W) {
  if (u.turn_gap_min == null) return null;
  const at = `${u.turn_gap_min} min on the ground at ${W.city(u.dest)}`;
  if (u.passed_min === 0 && (u.arr_delay ?? 0) > 0) return `${at}: the ${u.min_turn_min}-min minimum turn left room to absorb it all.`;
  if (u.slack_min < 0) return `${at}, ${-u.slack_min} under the ${u.min_turn_min}-min minimum turn: all ${u.passed_min} min carried on.`;
  if ((u.arr_delay ?? 0) <= 0) return `${at}: on time, nothing to carry.`;
  return `${at}: ${u.absorbed_min} min absorbed, ${u.passed_min} carried on.`;
}

export const nameOf = (name) => (name ?? '').replace(/ (Inc\.?|Co\.?|Corp\.?|Corporation|LLC)$/i, '').replace(/ Air Lines?$/, ' Airlines');
