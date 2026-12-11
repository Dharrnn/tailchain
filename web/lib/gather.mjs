// Everything one answer reads, as a fixed sequence of named queries. The page runs it against the live worker; the
// precompute script (web/export/precompute_first.mjs) runs it in Node and records every call, so the first paint
// uses rows of exactly the same statements with exactly the same parameters.
import { why, decisionChain } from './decision.mjs';
import { pickAdvisory } from './answer.mjs';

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
  if (!found.length) return { kind: 'none', carrier, flight };
  if (found.length > 1) return { kind: 'many', carrier, flight, found };
  return { kind: 'one', leg_id: found[0].leg_id, carrier, flight };
}

export async function gather(id, q, table) {
  const w = await q('why_late', { id, max_hops: 6 });
  const res = why(id, w.rows, table);
  const d = decisionChain(res);
  if (!res.found) return { id, res, d, found: false };
  const anchor = res.path[0];
  const root = d.root ? res.path.find((p) => p.leg_id === d.root.leg_id) : null;
  const none = { rows: [] };
  const chain = anchor.tail ? await q('chain', { tail: anchor.tail, date: id.slice(0, 10) }) : none;
  const aircraft = await q('aircraft', { id }).catch(() => none);
  const adv = root && !root.cancelled && d.decision !== 'untraceable' ? await q('advisory', { id: root.leg_id }).catch(() => none) : none;
  const last = chain.rows[chain.rows.length - 1];
  const after = last?.next_leg_id ? (await q('legs', { ids: [last.next_leg_id] }).catch(() => none)).rows[0] ?? null : null;
  return { id, res, d, found: true, root, chain: chain.rows, after, aircraft: aircraft.rows[0] ?? null,
    advisory: pickAdvisory(adv.rows, root), ms: { why: w.ms }, pre: Boolean(w.pre) };
}
