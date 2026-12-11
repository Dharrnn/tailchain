// TailChain's decision logic in JavaScript: a line-for-line port of the Python reference
// (tailchain/graph.py `attribute`, `bts_rule_root`, `trace_end`; tailchain/mcp.py `decision_chain`), spec 05 §1-§8.
// The page answers with these functions on the rows of queries/why_late.cypher, so its words match the CLI's.
// No DOM: shared by the page, the worker and the Node tests (tests/web/decision.test.mjs).

export const LATE_MIN = 15;
export const HEAVY_MIN = 60;
export const CANCEL_WINDOW_MIN = 1440;
export const MAX_HOPS = 6;

export const BTS_CAUSES = [
  ['late_aircraft_min', 'late aircraft delay'], ['carrier_min', 'carrier delay'],
  ['weather_min', 'weather delay'], ['nas_min', 'NAS delay'], ['security_min', 'security delay'],
];
export const OWN_CAUSES = ['carrier_min', 'weather_min', 'nas_min', 'security_min'];

export const CANCEL_CAUSE = { A: 'carrier', B: 'weather', C: 'NAS', D: 'security' };
export const CONTROL = { carrier: 'controllable', NAS: 'not_controllable', weather: 'not_controllable', security: 'not_controllable' };
const PHRASE = { carrier: 'a carrier (airline) delay', NAS: 'an air-traffic (NAS) delay', weather: 'a weather delay', security: 'a security delay' };
export const HARD_RULE = 'bts-codes-v1';
export const SOFT_RULE = 'slack-aware';
export const WEB_BASE = 'web/';

const nz = (v) => (v == null ? 0 : v);           // Python's `x or 0` for numbers
const signed = (n) => (n >= 0 ? `+${n}` : `${n}`); // Python's f"{n:+d}"

// Whole minutes since 2000-01-01T00:00 of a naive UTC ISO string (never `new Date(s)`: that reads local time).
const EPOCH_MS = Date.UTC(2000, 0, 1);
export function mins(iso) {
  if (iso == null) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?/.exec(String(iso));
  if (!m) throw new Error(`not an ISO date-time: ${iso}`);
  const ms = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] ?? 0));
  return Math.floor((ms - EPOCH_MS) / 60000);
}

// The learned minimum turn (05 §2), keyed on the departing leg's carrier and origin.
export function minTurnFor(table, carrier, airport) {
  if (table == null) return 50;
  if (typeof table === 'number') return table;
  const ca = table.carrier_airport ?? {};
  const k = `${carrier}:${airport}`;
  if (ca[k] != null) return ca[k];
  if (table.carrier?.[carrier] != null) return table.carrier[carrier];
  return table.global;
}

// The why_root_qpp.cypher parameters for a table (graph.min_turn_params).
export function minTurnParams(table) {
  if (typeof table === 'number') return { mt_ca: {}, mt_carrier: {}, mt_global: table };
  return { mt_ca: table.carrier_airport ?? {}, mt_carrier: table.carrier ?? {}, mt_global: table.global };
}

export function btsCheck(leg, claim, threshold = LATE_MIN) {
  if (claim === 'cancelled') return leg.cancelled ? 'agrees' : 'disagrees';
  if (leg.cancelled || BTS_CAUSES.every(([k]) => leg[k] == null)) return null;
  const la = nz(leg.late_aircraft_min);
  const own = Math.max(...OWN_CAUSES.map((k) => nz(leg[k])));
  if (claim === 'inherited') return la >= threshold ? 'agrees' : (own >= threshold ? 'disagrees' : null);
  return own >= threshold ? 'agrees' : (la >= threshold ? 'disagrees' : null);
}

// Largest field among keys, ties to the first in BTS_CAUSES order; [null, 0] if all 0.
export function cause(leg, keys) {
  let best = null;
  for (const [k, lab] of BTS_CAUSES) {
    if (!keys.includes(k)) continue;
    if (best === null || nz(leg[k]) > nz(leg[best[0]])) best = [k, lab];
  }
  const v = nz(leg[best[0]]);
  return v > 0 ? [best[1], v] : [null, 0];
}

// Copy rows into plain path objects (the walk annotates them; callers' rows stay untouched).
export function toPath(rows) {
  return [...rows].sort((a, b) => a.hops - b.hops).map((r) => ({ ...r }));
}

export function attribute(path, minTurn = null, threshold = LATE_MIN, heavy = HEAVY_MIN) {
  const out = attributeInner(path, minTurn, threshold, heavy);
  for (const row of path) if (row.bts == null) row.bts = 'none';
  return out;
}

function attributeInner(path, minTurn, threshold, heavy) {
  const anchor = path[0];
  const ups = path.slice(1);
  const carry = [];
  ups.forEach((u, i) => {
    const below = path[i];
    const mt = typeof minTurn === 'number' ? minTurn : minTurnFor(minTurn, below.carrier, below.origin);
    const gap = mins(below.sched_dep_utc) - mins(u.sched_arr_utc);
    const slack = gap - mt;
    const late = (u.cancelled || u.arr_delay == null) ? 0 : Math.max(0, u.arr_delay);
    const passed = Math.max(0, late - Math.max(0, slack));
    Object.assign(u, { turn_gap_min: gap, min_turn_min: mt, slack_min: slack, absorbed_min: late - passed,
      passed_min: passed, is_root: false, bts: null });
    carry.push(passed);
  });
  const walkOn = (c) => c >= threshold;
  anchor.bts = null;
  const out = { status: anchor.cancelled ? 'cancelled' : 'late', root: null, reason: null, end: null, path };
  if (!anchor.cancelled && (anchor.arr_delay == null || anchor.arr_delay < threshold)) {
    out.status = 'not late';
    return out;
  }
  let rootClaim = null;
  if (ups.length && carry[0] >= threshold) {
    for (let i = 0; i < ups.length; i++) {
      const u = ups[i];
      if (i + 1 < ups.length && walkOn(carry[i + 1])) continue;
      const nxt = i + 1 < ups.length ? ups[i + 1] : null;
      if (nxt !== null && nxt.cancelled && nz(u.dep_delay) >= threshold
          && nz(u.late_aircraft_min) >= threshold && nz(u.arr_delay) >= threshold) {
        out.root = nxt;
        out.reason = `cancelled upstream (${nxt.cancel_code})`;
        rootClaim = 'cancelled';
      } else if (!u.cancelled && nz(u.arr_delay) >= threshold) {
        out.root = u;
        rootClaim = 'own';
        let [label, v] = cause(u, OWN_CAUSES);
        if (btsCheck(u, 'own', threshold) === 'disagrees') {
          [label, v] = cause(u, BTS_CAUSES.map(([k]) => k));
          out.reason = `inferred; BTS coded ${label} ${v} min at ${u.origin}`;
        } else if (label === null) {
          out.reason = `delay with no BTS cause at ${u.origin}`;
        } else {
          out.reason = `${label} at ${u.origin}`;
        }
      }
      break;
    }
  }
  if (out.root === null && (anchor.cancelled || nz(anchor.arr_delay) >= heavy)) {
    for (let i = 0; i < ups.length; i++) {
      const u = ups[i];
      if (u.cancelled) {
        if (mins(anchor.sched_dep_utc) - mins(u.sched_dep_utc) <= CANCEL_WINDOW_MIN) {
          out.root = u;
          out.reason = `cancelled upstream (${u.cancel_code})`;
          rootClaim = 'cancelled';
        }
        break;
      }
      if (carry[i] <= 0) break;
    }
  }
  if (out.root !== null) {
    out.root.is_root = true;
    const rootIdx = ups.indexOf(out.root);
    ups.forEach((u, i) => {
      if (i > rootIdx) return;
      if (u.cancelled) u.bts = btsCheck(u, 'cancelled', threshold);
      else if (i === rootIdx) u.bts = btsCheck(u, rootClaim, threshold);
      else if (nz(u.arr_delay) >= threshold) u.bts = btsCheck(u, 'inherited', threshold);
    });
    anchor.bts = anchor.cancelled ? 'agrees' : btsCheck(anchor, 'inherited', threshold);
  } else {
    out.end = traceEnd(path, threshold);
    out.reason = 'no upstream cause: ' + endText(out.end, ups[0] ?? null, threshold);
    if (!anchor.cancelled && nz(anchor.late_aircraft_min) >= threshold) anchor.bts = 'disagrees';
  }
  return out;
}

export function endText(end, inbound, threshold = LATE_MIN) {
  if (end === 'no_link') return 'no earlier leg on this aircraft';
  if (end === 'inbound_cancelled') {
    const code = inbound.cancel_code;
    return `the inbound ${inbound.leg_id} was cancelled` + (code ? ` (${code})` : '');
  }
  if (end === 'inbound_diverted') return `the inbound ${inbound.leg_id} diverted (no arrival)`;
  if (end === 'inbound_uncoded') return `the inbound ${inbound.leg_id} arrived ${signed(inbound.arr_delay)} min (under ${threshold})`;
  return 'the delay is absorbed by turns';
}

export function traceEnd(path, threshold = LATE_MIN) {
  if (path.length < 2) return 'no_link';
  const p = path[1];
  if (p.cancelled) return 'inbound_cancelled';
  if (p.arr_delay == null) return 'inbound_diverted';
  return p.arr_delay < threshold ? 'inbound_uncoded' : 'absorbed_by_turn';
}

// The hard rule, bts-codes-v1 (05 §6).
export function btsRuleRoot(path, threshold = LATE_MIN) {
  const walk = [];
  for (const u of path.slice(1)) {
    if (!(u.cancelled || (u.arr_delay != null && u.arr_delay >= threshold))) break;
    walk.push(u);
  }
  return walk.find((u) => u.cancelled || nz(u.late_aircraft_min) < threshold) ?? (walk.length ? walk[walk.length - 1] : null);
}

// graph.why without as_of: the walk on why_late rows. `rows` empty = no such leg.
export function why(legId, rows, minTurn) {
  if (!rows || !rows.length) return { leg_id: legId, found: false, status: null, root: null, reason: null, end: null, path: [] };
  const path = toPath(rows);
  const res = attribute(path, minTurn);
  return { leg_id: legId, found: true, ...res };
}

export function rootCause(leg) {
  if (leg.cancelled) return [CANCEL_CAUSE[leg.cancel_code] ?? 'unknown', null];
  const [label, m] = cause(leg, OWN_CAUSES);
  if (label === null || btsCheck(leg, 'own', 15) === 'disagrees') return ['unknown', nz(leg.late_aircraft_min)];
  return [label.split(' ')[0], m];
}

export function ownRoot(anchor) {
  const late = anchor.cancelled || nz(anchor.arr_delay) >= 15;
  const own = anchor.cancelled || nz(anchor.late_aircraft_min) < 15;
  return late && own && rootCause(anchor)[0] !== 'unknown' ? anchor : null;
}

export const legName = (leg) => `${leg.carrier}${leg.flight} ${leg.origin}→${leg.dest}`;

const END_PHRASE = {
  no_link: () => 'no earlier leg on this aircraft is in the data',
  inbound_cancelled: (inb) => `the inbound ${inb} was cancelled, which the slack-aware rule does not blame`,
  inbound_diverted: (inb) => `the inbound ${inb} diverted (no arrival)`,
  inbound_uncoded: (inb, d) => `the inbound ${inb} arrived ${d} min (under 15 late)`,
  absorbed_by_turn: (inb, d) => `the inbound ${inb}'s ${d} min were absorbed by the scheduled turn`,
};

function untraced(name, what, path, end) {
  const anchor = path[0];
  const la = nz(anchor.late_aircraft_min);
  const inb = path.length > 1 ? path[1] : null;
  const coded = la >= 15 && !anchor.cancelled ? `BTS codes ${la} min of it late aircraft` : 'BTS codes no own cause on it';
  const ends = END_PHRASE[end](inb && legName(inb), inb && inb.arr_delay != null ? signed(inb.arr_delay) : null);
  const [own, m] = cause(anchor, OWN_CAUSES);
  const also = own && !anchor.cancelled ? ` (BTS also codes ${m} min ${own} on this flight itself)` : '';
  return `${name} ${what}; ${coded}, but ${ends}, so the trace ends there and this data cannot say whether the airline caused it${also}.`;
}

export function span(anchor, root) {
  const m = mins(anchor.sched_arr_utc) - mins(root.sched_dep_utc);
  return [m, `${Math.floor(m / 60)} h ${((m % 60) + 60) % 60} min`];
}

const OWN_SHORT = [['carrier_min', 'carrier'], ['weather_min', 'weather'], ['nas_min', 'NAS'], ['security_min', 'security']];

export function added(path, k) {
  const out = {};
  for (let i = 1; i < k; i++) {
    const h = path[i];
    const passedIn = path[i + 1]?.passed_min;
    const own = OWN_SHORT.filter(([f]) => nz(h[f]) > 0).map(([f, lab]) => [nz(h[f]), lab])
      .sort((a, b) => b[0] - a[0]); // stable: equal causes keep OWN_SHORT order
    if (h.arr_delay == null || passedIn == null || own.reduce((s, [m]) => s + m, 0) < 15) continue;
    if (h.arr_delay - passedIn > 0) out[i] = { minutes: h.arr_delay - passedIn, bts: own.map(([m, lab]) => `${lab} ${m}`).join(', ') };
  }
  return out;
}

const hop = (h, role, add = null) => ({ leg_id: h.leg_id, role, arr_delay: h.arr_delay ?? null, bts: h.bts || 'none',
  passed_min: h.passed_min ?? null, added: add ?? null });

export function decisionChain(res, asOf = null) {
  const leg = res.leg_id;
  const verify = `.venv/bin/python -m tailchain.cli why ${leg} --json` + (asOf ? ` --as-of ${asOf}` : '');
  const out = { decision: 'untraceable', summary: null, root: null, confidence: 'low', verify,
    needs_judgment: true, end: null, chain: [],
    rules: { hard: HARD_RULE, soft: SOFT_RULE, agree: true, hard_root: null },
    open: `${WEB_BASE}?leg=${encodeURIComponent(leg).replace(/%3A/gi, ':')}` };
  if (!res.found) {
    out.summary = `No leg ${leg} in this store.`;
    return out;
  }
  const path = res.path;
  const anchor = path[0];
  const name = legName(anchor);
  if (res.status === 'not late') {
    return { ...out, decision: 'not_late', needs_judgment: false, confidence: 'high', chain: [hop(anchor, 'asked')],
      summary: anchor.arr_delay == null
        ? `${name} was diverted: BTS records no arrival delay for it, nothing to explain.`
        : `${name} arrived ${signed(anchor.arr_delay)} min: not late (under 15 min), nothing to explain.` };
  }
  if (res.status !== 'late' && res.status !== 'cancelled') {
    const flown = res.status === 'departed' ? 'has departed but not landed yet' : 'has not flown yet';
    return { ...out, decision: 'not_yet_known', needs_judgment: false, confidence: 'high', chain: [hop(anchor, 'asked')],
      summary: `As of ${asOf}, ${name} (scheduled ${anchor.sched_dep_utc}) ${flown}: outcome not known.` };
  }
  const soft = res.root ?? ownRoot(anchor);
  const hard = btsRuleRoot(path) ?? ownRoot(anchor);
  const agree = (soft ? soft.leg_id : null) === (hard ? hard.leg_id : null);
  out.rules = { ...out.rules, agree, hard_root: hard ? { leg_id: hard.leg_id, cause: rootCause(hard)[0], hops_back: hard.hops } : null };
  const what = anchor.cancelled ? 'was cancelled' : `arrived ${signed(anchor.arr_delay)} min late`;
  if (soft === null) {
    out.end = res.end || traceEnd(path);
    out.chain = [hop(anchor, 'asked')];
    out.summary = untraced(name, what, path, out.end);
    return out;
  }
  const [c, m] = rootCause(soft);
  const k = soft.hops;
  out.root = { leg_id: soft.leg_id, cause: c, minutes: m, hops_back: k, cancel_code: soft.cancelled ? (soft.cancel_code ?? null) : null };
  const add = added(path, k);
  out.chain = path.slice(0, k + 1).map((h, i) => [h, i]).reverse()
    .map(([h, i]) => hop(h, h === soft && k ? 'root' : h === anchor ? 'asked' : 'inherited', add[i]));
  const where = k === 0 ? 'on this flight itself'
    : `${k} flight${k > 1 ? 's' : ''} back (${span(anchor, soft)[1]} earlier, scheduled) on ${legName(soft)}`;
  out.root.span_min = k ? span(anchor, soft)[0] : 0;
  const started = soft.cancelled ? `cancelled (BTS code ${soft.cancel_code}, ${c})` : `${PHRASE[c] ?? 'a delay'} of ${m} min`;
  const decision = CONTROL[c] ?? 'untraceable';
  const verdict = {
    controllable: "so it was the airline's own delay",
    not_controllable: `so it was not the airline's own delay (BTS: ${c})`,
    untraceable: 'but BTS codes that leg late-aircraft as well (or gives no cause), so the trace stops '
      + 'short of the real start and this data cannot say whether the airline caused it',
  }[decision];
  const more = Object.entries(add).sort((a, b) => b[0] - a[0])
    .map(([i, a]) => ` (+${a.minutes} min added on ${legName(path[i])}, BTS: ${a.bts})`).join('');
  const [own, ownMin] = k ? cause(anchor, OWN_CAUSES) : [null, 0];   // AA2976: 511 carrier min of its own
  const also = own && !anchor.cancelled ? ` (BTS also codes ${ownMin} min ${own} on this flight itself)` : '';
  out.summary = `${name} ${what}; it started ${where}: ${started}, ${verdict}${more}${also}.`;
  const hopsDisagree = out.chain.some((h) => h.bts === 'disagrees');
  const hardDecision = hard ? (CONTROL[rootCause(hard)[0]] ?? 'untraceable') : 'untraceable';
  out.decision = decision;
  out.needs_judgment = decision === 'untraceable' || !agree;
  out.confidence = decision === 'untraceable' || hardDecision !== decision ? 'low'
    : agree && !hopsDisagree ? 'high' : 'medium';
  return out;
}

// graph.qpp_agrees: the one-statement root (why_root_qpp.cypher) against attribute()'s root.
export function qppAgrees(res, qppRoot) {
  const root = res.root;
  if (root && root.cancelled) return null;
  return (qppRoot ?? null) === (root ? root.leg_id : null);
}

// Python's names, for readers comparing with the reference.
export { decisionChain as decision_chain, btsRuleRoot as bts_rule_root, traceEnd as trace_end };

// tailchain/cli.py _tail_break: a no_link trace whose aircraft has an earlier leg in the data that is not linked to it
// (queries/tail_previous.cypher's row `prev`) names that leg, and the end becomes tail_break. Returns new {d, res}.
// When that leg does land at this flight's airport, the link failed on time instead (tailchain/build.py GAP_MIN,
// GAP_MAX): it is due to land after this flight leaves (overlapping schedule records), or more than 24 h before it.
export const GAP_MIN = -30, GAP_MAX = 1440;
export function tailBreakKind(prev, anchor) {
  if (prev.dest !== anchor.origin || !prev.sched_arr_utc || !anchor.sched_dep_utc) return 'elsewhere';
  const gap = mins(anchor.sched_dep_utc) - mins(prev.sched_arr_utc);
  return gap < GAP_MIN ? 'overlap' : gap > GAP_MAX ? 'stale' : 'elsewhere';
}
export function tailBreakPhrase(prev, anchor) {
  const head = `this aircraft's previous leg in the data, ${prev.carrier}${prev.flight} ${prev.origin}→${prev.dest} (${prev.leg_id})`;
  const land = String(prev.sched_arr_utc).slice(11, 16), dep = String(anchor.sched_dep_utc).slice(11, 16);
  const kind = tailBreakKind(prev, anchor);
  if (kind === 'overlap') return `${head}, is scheduled to land at ${anchor.origin} at ${land}Z, after this flight's ${dep}Z departure (an aircraft swap or overlapping schedule records)`;
  if (kind === 'stale') return `${head}, is scheduled to land at ${anchor.origin} at ${land}Z on ${String(prev.sched_arr_utc).slice(0, 10)}, more than 24 h before this flight's ${dep}Z departure (outside the 24 h window in which legs are linked)`;
  return `${head}, does not connect to ${anchor.origin} (an aircraft swap or a conflicting tail record)`;
}
export function tailBreak(d, res, prev) {
  if (d.end !== 'no_link' || !prev || !res.path?.[0]) return { d, res };
  const broke = tailBreakPhrase(prev, res.path[0]);
  const swap = (s, old) => (s == null ? s : s.split(old).join(broke));
  return { d: { ...d, summary: swap(d.summary, END_PHRASE.no_link()), end: 'tail_break' },
    res: { ...res, reason: swap(res.reason, 'no earlier leg on this aircraft') } };
}
