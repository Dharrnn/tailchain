// Everything one answer reads, as a fixed sequence of named queries. The page runs it against the live worker; the
// precompute script (web/export/precompute_first.mjs) runs it in Node and records every call, so the first paint
// uses rows of exactly the same statements with exactly the same parameters.
import { why, decisionChain, tailBreak } from './decision.mjs';
import { pickAdvisory } from './answer.mjs';
import { cardLegs, marketedNote } from './context.mjs';

export const keyOf = (name, params) => `${name}|${JSON.stringify(params ?? {})}`;

// A typed flight to leg ids: {kind: 'bad'} | {kind: 'none'} | {kind: 'many', found} | {kind: 'one', leg_id}.
export async function resolveFlight(raw, date, q, carriers) {
  const text = String(raw ?? '').replace(/\s+/g, '').toUpperCase();
  const m = /^([A-Z0-9]{2})(\d{1,4})$/.exec(text) ?? (/^(\d{1,4})$/.test(text) ? [text, null, text] : null);
  if (!m || (m[1] && /^\d\d$/.test(m[1]))) return { kind: 'bad', text };
  const [, carrier, number] = m;
  const flight = String(+number);
  const found = [];
  for (const c of carrier ? [carrier] : carriers) {
    const { rows } = await q('flight_lookup', { carrier: c, flight, date });
    rows.forEach((r) => found.push({ ...r, carrier: c, flight }));
  }
  if (!found.length && carrier) {
    // the number on the ticket (codeshare): AA5376 is sold by American and operated by PSA as OH5376 (MARKETED_BY)
    const { rows } = await q('flight_lookup_marketed', { carrier, flight: +flight, date });
    const sold = rows.map((r) => ({ ...r, carrier: r.operating.slice(0, 2), flight: r.operating.slice(2) }));
    if (sold.length === 1) return { kind: 'one', leg_id: sold[0].leg_id, carrier, flight, marketed: marketedNote(carrier, flight, rows[0]) };
    if (sold.length > 1) return { kind: 'many', carrier, flight, found: sold, marketed: true };
  }
  if (!found.length) return { kind: 'none', carrier, flight };
  if (found.length > 1) return { kind: 'many', carrier, flight, found };
  return { kind: 'one', leg_id: found[0].leg_id, carrier, flight };
}

export async function gather(id, q, table) {
  const w = await q('why_late', { id, max_hops: 6 });
  let res = why(id, w.rows, table);
  let d = decisionChain(res);
  if (!res.found) return { id, res, d, found: false };
  let tailPrev = null;
  if (d.end === 'no_link' && res.path[0].tail) {   // the CLI's tail_break (tailchain/cli.py _tail_break)
    tailPrev = (await q('tail_previous', { id })).rows[0] ?? null;
    ({ d, res } = tailBreak(d, res, tailPrev));
  }
  const anchor = res.path[0];
  const root = d.root ? res.path.find((p) => p.leg_id === d.root.leg_id) : null;
  const none = { rows: [] };
  const chain = anchor.tail ? await q('chain', { tail: anchor.tail, date: id.slice(0, 10) }) : none;
  const aircraft = await q('aircraft', { id }).catch(() => none);
  const adv = root && !root.cancelled && d.decision !== 'untraceable' ? await q('advisory', { id: root.leg_id }).catch(() => none) : none;
  const last = chain.rows[chain.rows.length - 1];
  const after = last?.next_leg_id ? (await q('legs', { ids: [last.next_leg_id] }).catch(() => none)).rows[0] ?? null : null;
  return { id, res, d, found: true, root, chain: chain.rows, after, aircraft: aircraft.rows[0] ?? null,
    advisory: pickAdvisory(adv.rows, root), tailPrev, ms: { why: w.ms }, pre: Boolean(w.pre) };
}

// The graph card's relationships: one statement for every shown leg (context.cypher). Its legs are loaded with the
// answer's, so it never waits for the rest of the graph.
export async function gatherContext(c, q) {
  const ids = cardLegs(c.res, c.d).map((l) => l.leg_id);
  if (!ids.length) return { rows: [], pre: false };
  const r = await q('context', { ids });
  return { rows: r.rows, ms: r.ms, pre: Boolean(r.pre) };
}

// TailChain's Decision about the leg and the ones decided before it (decision.cypher, precedents.cypher). Decisions
// load last, after every day, so on a first visit these wait for the whole graph: the page never awaits them.
export async function gatherDecided(c, q) {
  if (c.d.decision === 'not_late') return { decision: null, rows: [], pre: false };
  const dec = await q('decision', { id: c.id });
  const decision = dec.rows[0] ?? null;
  if (!decision) return { decision: null, rows: [], pre: Boolean(dec.pre) };
  const p = await q('precedents', { id: c.id });
  return { decision, rows: p.rows, ms: p.ms, pre: Boolean(dec.pre && p.pre) };
}

// The agents' Judgments ON that Decision (judgments.cypher, the Judgment Ledger). They load after the Decisions, so on
// a first visit this waits for the whole graph too (precomputed rows for the example flights paint first).
export async function gatherJudged(c, q) {
  if (c.d.decision === 'not_late') return { rows: [], pre: false };
  const r = await q('judgments', { id: c.id });
  return { rows: r.rows, ms: r.ms, pre: Boolean(r.pre) };
}
