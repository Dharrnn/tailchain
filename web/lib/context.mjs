// The answer's connected context (the graph card under the headline), the "Decided before" strip, the codeshare note
// and the "What this means for you" line. Pure: no DOM, testable in Node. The rows come from live Relate queries
// (web/queries/context.cypher, queries/decision.cypher, queries/precedents.cypher).

// ---- the model: which nodes and relationships the card shows -------------------------------------------------------
// The legs back to the root along NEXT_ON_TAIL (oldest first), the aircraft they are FLOWN_BY, their airports (FROM,
// TO), the hub bank the asked leg leaves in (with every shown leg's link to it), the root's FAA advisories
// (WAITED_DURING, UNDER_ADVISORY) and TailChain's Decision (ABOUT, ROOTED_AT). `decision` is the live Decision row;
// without it the node is drawn from the page's own decision `d` and marked provisional.
export function cardLegs(res, d) {
  const path = res?.path ?? [];
  if (!path.length) return [];
  const k = d?.root ? Math.min(d.root.hops_back, path.length - 1) : d?.decision === 'not_late' ? 0 : Math.min(1, path.length - 1);
  return path.slice(0, k + 1).reverse();
}

export function contextModel({ res, d, rows = [], decision = null, advisory = null, decisionLive = Boolean(decision), judgments = [] }) {
  const legs = cardLegs(res, d);
  if (!legs.length) return { nodes: [], edges: [] };
  const asked = legs[legs.length - 1];
  const root = d?.root ? legs.find((l) => l.leg_id === d.root.leg_id) ?? null : null;
  const ids = new Set(legs.map((l) => l.leg_id));
  const mine = rows.filter((r) => ids.has(r.leg_id));
  const nodes = [];
  const edges = [];
  const seen = new Map();
  const node = (n) => (seen.has(n.id) ? seen.get(n.id) : (seen.set(n.id, n), nodes.push(n), n));
  const roleOf = (l) => (l === asked ? 'asked' : root && l.leg_id === root.leg_id ? 'root' : root ? 'inh' : 'end');
  legs.forEach((l, i) => {
    node({ id: l.leg_id, kind: 'Leg', role: roleOf(l), row: l, order: i });
    if (i > 0) {
      const u = legs[i - 1];
      edges.push({ from: u.leg_id, to: l.leg_id, type: 'NEXT_ON_TAIL', hot: Boolean(root), turn: u.turn_gap_min ?? null,
        passed: u.passed_min ?? null });
    }
  });
  for (const r of mine.filter((x) => x.rel === 'FLOWN_BY')) {
    node({ id: `ac:${r.key}`, kind: 'Aircraft', props: r.node });
    edges.push({ from: r.leg_id, to: `ac:${r.key}`, type: 'FLOWN_BY' });
  }
  for (const r of mine.filter((x) => x.rel === 'FROM' || x.rel === 'TO')) {
    node({ id: `ap:${r.key}`, kind: 'Airport', props: r.node });
    edges.push({ from: r.leg_id, to: `ap:${r.key}`, type: r.rel });
  }
  // the hub bank the asked leg leaves in, and every shown leg linked to that bank
  const banks = new Set(mine.filter((x) => x.leg_id === asked.leg_id && x.rel === 'DEPARTS_IN').map((x) => x.key));
  for (const r of mine.filter((x) => (x.rel === 'DEPARTS_IN' || x.rel === 'ARRIVES_IN') && banks.has(x.key))) {
    node({ id: `bk:${r.key}`, kind: 'Bank', props: r.node });
    edges.push({ from: r.leg_id, to: `bk:${r.key}`, type: r.rel });
  }
  // the root's advisories: the ones its Decision CITES and the one the answer names; else the longest WAITED_DURING
  if (root) {
    const faa = mine.filter((x) => x.leg_id === root.leg_id && (x.rel === 'WAITED_DURING' || x.rel === 'UNDER_ADVISORY'));
    const want = new Set([...(decision?.cites ?? []).map((c) => c.advisory), advisory?.advisory].filter(Boolean));
    let keep = faa.filter((x) => want.has(x.key));
    if (!keep.length) {
      const best = faa.filter((x) => x.rel === 'WAITED_DURING').sort((a, b) => (b.overlap_min ?? 0) - (a.overlap_min ?? 0))[0]
        ?? faa[0];
      keep = best ? faa.filter((x) => x.key === best.key) : [];
    }
    const keys = [...new Set(keep.map((x) => x.key))].slice(0, 2);
    for (const r of faa.filter((x) => keys.includes(x.key))) {
      node({ id: `adv:${r.key}`, kind: 'Advisory', props: r.node });
      edges.push({ from: r.leg_id, to: `adv:${r.key}`, type: r.rel, overlap: r.overlap_min ?? null });
    }
  }
  // TailChain's Decision: derived, not BTS data
  const verdict = decision?.verdict ?? (d && d.decision !== 'not_late' ? d.decision : null);
  if (verdict) {
    const dn = node({ id: `dec:${asked.leg_id}`, kind: 'Decision', live: decisionLive, props: {
      id: decision?.decision_id ?? `why:${asked.leg_id}`, verdict, cause: decision?.cause ?? d?.root?.cause ?? null,
      hops: decision?.hops_back ?? d?.root?.hops_back ?? null, confidence: decision?.confidence ?? d?.confidence ?? null } });
    edges.push({ from: dn.id, to: asked.leg_id, type: 'ABOUT' });
    const rootId = decision ? decision.root_leg_id : root?.leg_id;
    if (rootId && ids.has(rootId)) edges.push({ from: dn.id, to: rootId, type: 'ROOTED_AT', long: rootId !== asked.leg_id });
    // the agents' Judgments ON it (the Judgment Ledger, judgments.cypher): derived too, so dashed; CITES_LEG only to the
    // legs this card shows (the card's legs are the walk's, never widened for a Judgment)
    for (const j of (judgments ?? []).filter((x) => x.current !== false).slice(0, 3)) {
      const jn = node({ id: `jd:${j.judgment_id}`, kind: 'Judgment', props: { id: j.judgment_id, by: j.by, verdict: j.verdict,
        confidence: j.confidence, tailchain: j.tailchain_verdict, legs: j.legs ?? [] } });
      edges.push({ from: jn.id, to: dn.id, type: 'ON' });
      for (const l of j.legs ?? []) if (ids.has(l.leg_id)) edges.push({ from: jn.id, to: l.leg_id, type: 'CITES_LEG', role: l.role });
    }
  }
  return { nodes, edges };
}

// ---- the layout ------------------------------------------------------------------------------------------------------
// Wide: the legs in a row (oldest left); the aircraft and the Decision above; airports, advisory and bank below, each
// at the mean position of the legs it links to. Narrow (phone): the legs in a column, everything else in a band on the
// right, the aircraft on top with FLOWN_BY as a bus down the left. Returns nodes with x, y, w, h (and r for circles).
export const LEG = { w: 172, h: 64, minW: 150, gap: 112 };
export const JUDGMENT = { w: 196, h: 50 };
const JROW = 74;   // the Judgment row's height above the card, when an agent judged the Decision

export function spread(items, lo, hi, gap) {
  // 1-D: keep the order of `want`, push apart to `gap`, then fit inside [lo, hi]. items: {want, size}; returns starts.
  const order = items.map((it, i) => ({ ...it, i })).sort((a, b) => a.want - b.want || a.i - b.i);
  const pos = new Array(items.length);
  let at = lo;
  for (const it of order) { const s = Math.max(at, it.want - it.size / 2); pos[it.i] = s; at = s + it.size + gap; }
  let end = hi;
  for (const it of [...order].reverse()) { if (pos[it.i] + it.size > end) pos[it.i] = end - it.size; end = pos[it.i] - gap; }
  const first = order.length ? pos[order[0].i] : lo;
  if (first < lo) { const sh = lo - first; for (const it of order) pos[it.i] += sh; } // too many to fit: overflow right
  return pos;
}

const textW = (s, px) => Math.round(String(s ?? '').length * px * 0.6);

// A walk too long for the width is laid out wider and the SVG scales down to fit (never the phone layout on a desktop).
export function layoutContext(model, width, opts = {}) {
  const n = model.nodes.filter((x) => x.kind === 'Leg').length;
  const narrow = opts.narrow ?? width < 640;
  if (narrow) return layoutNarrow(model, width);
  const fits = (w, g) => n * w + (n - 1) * g <= width - 16;
  let lw = LEG.w;
  let gap = n > 1 ? Math.min(150, Math.max(LEG.gap, Math.floor((width - 16 - n * lw) / (n - 1)))) : LEG.gap;
  if (!fits(lw, gap)) { lw = LEG.minW; gap = LEG.gap; }
  return layoutWide(model, Math.max(width, n * lw + (n - 1) * gap + 16), lw, gap, opts.labelOf ?? (() => ''));
}

function anchorsOf(model, byId) {
  // for each non-leg node: the positions along the legs' axis it wants (mean of the legs it links to)
  const want = new Map();
  for (const e of model.edges) {
    const leg = byId.get(e.from)?.kind === 'Leg' ? byId.get(e.from) : byId.get(e.to)?.kind === 'Leg' ? byId.get(e.to) : null;
    const other = leg === byId.get(e.from) ? byId.get(e.to) : byId.get(e.from);
    if (!leg || !other || other.kind === 'Leg') continue;
    const f = e.type === 'FROM' ? 0.25 : e.type === 'TO' ? 0.75 : 0.5;
    (want.get(other.id) ?? want.set(other.id, []).get(other.id)).push({ leg, f });
  }
  return want;
}

function layoutWide(model, width, lw, gap, labelOf) {
  const byId = new Map(model.nodes.map((x) => [x.id, { ...x }]));
  const legs = [...byId.values()].filter((x) => x.kind === 'Leg').sort((a, b) => a.order - b.order);
  const total = legs.length * lw + (legs.length - 1) * gap;
  const x0 = Math.round((width - total) / 2);
  const hasDecision = [...byId.values()].some((x) => x.kind === 'Decision');
  const legY = 150;
  legs.forEach((l, i) => Object.assign(l, { x: x0 + i * (lw + gap), y: legY, w: lw, h: LEG.h }));
  const want = anchorsOf(model, byId);
  const at = (id) => { const a = want.get(id) ?? []; return a.length ? a.reduce((s, { leg, f }) => s + leg.x + leg.w * f, 0) / a.length : width / 2; };
  // top band: aircraft and Decision
  const top = [...byId.values()].filter((x) => x.kind === 'Aircraft' || x.kind === 'Decision');
  const asked = legs[legs.length - 1];
  for (const t of top) {
    t.w = t.kind === 'Decision' ? 236 : 176;
    t.h = t.kind === 'Decision' ? 60 : 48;
    t.y = t.kind === 'Decision' ? 40 : 46;
    t.want = t.kind === 'Decision' ? asked.x + asked.w / 2 + (legs.length > 1 ? 0 : 110) : (legs.length > 1 ? at(t.id) : asked.x + asked.w / 2 - 110);
  }
  if (hasDecision && legs.length > 1) {
    const ac = top.find((t) => t.kind === 'Aircraft');
    const dec = top.find((t) => t.kind === 'Decision');
    if (ac && dec && ac.want + ac.w / 2 + 40 > dec.want - dec.w / 2) ac.want = dec.want - dec.w / 2 - 40 - ac.w / 2;
  }
  spread(top.map((t) => ({ want: t.want, size: t.w })), 8, width - 8, 40).forEach((s, i) => { top[i].x = s; });
  // bottom band: airports (circles), the advisory, the bank
  const bottom = [...byId.values()].filter((x) => x.kind === 'Airport' || x.kind === 'Advisory' || x.kind === 'Bank');
  const botY = legY + LEG.h + 96;
  for (const b of bottom) {
    if (b.kind === 'Airport') { b.r = 22; b.w = Math.max(64, textW(labelOf(b), 12) + 8); b.h = 66; }
    else if (b.kind === 'Advisory') { b.w = 236; b.h = 56; }
    else { b.w = 168; b.h = 52; }
    b.y = botY;
    b.want = at(b.id) + (b.kind === 'Advisory' ? -40 : 0);
  }
  spread(bottom.map((b) => ({ want: b.want, size: b.w })), 8, width - 8, 22).forEach((s, i) => { bottom[i].x = s; });
  // the agents' Judgments: a row above everything, over the Decision they are ON
  const judged = [...byId.values()].filter((x) => x.kind === 'Judgment');
  if (judged.length) {
    const dec = top.find((t) => t.kind === 'Decision');
    for (const x of byId.values()) if (x.kind !== 'Judgment') x.y += JROW;
    judged.forEach((j, i) => Object.assign(j, { w: JUDGMENT.w, h: JUDGMENT.h, y: 8,
      want: (dec ? dec.x + dec.w / 2 : width / 2) + (i - (judged.length - 1) / 2) * (JUDGMENT.w + 24) }));
    spread(judged.map((j) => ({ want: j.want, size: j.w })), 8, width - 8, 24).forEach((s, i) => { judged[i].x = s; });
  }
  const nodes = [...byId.values()];
  const height = Math.max(...nodes.map((x) => x.y + x.h)) + 16;
  return { width, height, narrow: false, nodes, edges: model.edges };
}

function layoutNarrow(model, width) {
  const byId = new Map(model.nodes.map((x) => [x.id, { ...x }]));
  const legs = [...byId.values()].filter((x) => x.kind === 'Leg').sort((a, b) => a.order - b.order);
  const lw = Math.min(176, Math.round(width * 0.5));
  const bus = 16;                   // FLOWN_BY bus lane on the left
  const ac = [...byId.values()].find((x) => x.kind === 'Aircraft');
  const top = ac ? 58 : 4;
  const step = LEG.h + 62;
  legs.forEach((l, i) => Object.assign(l, { x: bus, y: top + i * step, w: lw - bus, h: LEG.h }));
  if (ac) Object.assign(ac, { x: 0, y: 0, w: lw, h: 42 });
  const want = anchorsOf(model, byId);
  const at = (id) => { const a = (want.get(id) ?? []); return a.length ? a.reduce((s, { leg, f }) => s + leg.y + leg.h * f, 0) / a.length : top; };
  const bx = lw + 32;
  const band = [...byId.values()].filter((x) => x.kind !== 'Leg' && x.kind !== 'Aircraft');
  for (const b of band) {
    b.x = bx;
    b.w = Math.min(width - bx, 260);
    if (b.kind === 'Airport') { b.r = 16; b.h = 40; }
    else if (b.kind === 'Decision') b.h = 60;
    else if (b.kind === 'Judgment') { b.h = JUDGMENT.h; b.w -= 10; }   // narrower: its ON line runs up the right
    else b.h = 54;
    b.want = b.kind === 'Decision' ? (legs[0].y + legs[legs.length - 1].y + LEG.h) / 2 : at(b.id);
  }
  // the Judgments stack right under the Decision they are ON
  const decN = band.find((b) => b.kind === 'Decision');
  band.filter((b) => b.kind === 'Judgment').forEach((b, i) => { b.want = (decN?.want ?? top) + 1 + i; });
  const lo = ac ? top : 0;
  spread(band.map((b) => ({ want: b.want, size: b.h })), lo, Math.max(lo + 10, legs[legs.length - 1].y + LEG.h + 200), 10)
    .forEach((s, i) => { band[i].y = s; });
  const nodes = [...byId.values()];
  const height = Math.max(...nodes.map((x) => x.y + x.h)) + 12;
  return { width, height, narrow: true, nodes, edges: model.edges };
}

// ---- "Decided before": tailchain/mcp.py precedent_groups and _verdicts, ported ---------------------------------------
export const VERDICTS = ['controllable', 'not_controllable', 'untraceable'];
export function verdictCounts(rows) {
  const out = {};
  for (const v of VERDICTS) { const c = rows.filter((r) => r.verdict === v).length; if (c) out[v] = c; }
  return out;
}
const DEC_KEYS = ['decision_id', 'leg_id', 'verdict', 'cause', 'root_leg_id', 'root_airport', 'hops_back', 'at'];
const group = (by, key, rows, limit) => ({ by, key, total: rows.length, verdicts: verdictCounts(rows),
  decisions: rows.slice(0, limit).map((r) => Object.fromEntries(DEC_KEYS.map((k) => [k, r[k]]))) });

export function precedentGroups(decision, rows, limit = 5) {
  const groups = [];
  const airport = decision?.root_airport;
  const byRoot = rows.filter((r) => r.by === 'root_airport');
  if (airport) {
    groups.push(group('root_airport', airport, byRoot, limit));
    groups.push(group('same_cause', `${decision.cause} at ${airport}`, byRoot.filter((r) => r.cause === decision.cause), limit));
  }
  for (const c of decision?.cites ?? []) groups.push(group('advisory', c.advisory, rows.filter((r) => r.by === 'advisory' && r.key === c.advisory), limit));
  if (decision?.tail) groups.push(group('tail', decision.tail, rows.filter((r) => r.by === 'tail'), limit));
  return groups;
}

const VERDICT_WORDS = { controllable: "the airline's", not_controllable: "not the airline's", untraceable: "can't tell" };
const CAUSE_PHRASE = { NAS: 'air traffic', weather: 'weather', security: 'security', carrier: "the airline's own delay" };
const plural = (n, one, many) => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;

// One line per group with earlier decisions, in TailChain's own voice (the verdicts are derived, not BTS's).
export function precedentLines(groups, city = (c) => c, advisoryWord = () => 'FAA program') {
  const out = [];
  for (const g of groups) {
    if (!g.total) continue;
    const split = Object.entries(g.verdicts).sort((a, b) => b[1] - a[1]).map(([v, c]) => `${c.toLocaleString('en-US')} ${VERDICT_WORDS[v]}`).join(', ');
    let text;
    if (g.by === 'root_airport') text = `TailChain has decided ${plural(g.total, 'earlier delay', 'earlier delays')} traced to ${city(g.key)}: ${split}`;
    else if (g.by === 'same_cause') {
      const [cause, , at] = g.key.split(' ');
      text = `${g.total.toLocaleString('en-US')} ${g.total === 1 ? 'was' : 'were'} ${CAUSE_PHRASE[cause] ?? cause} at ${city(at)}`;
    } else if (g.by === 'advisory') text = `${g.total.toLocaleString('en-US')} cite the same ${advisoryWord(g.key)}`;
    else text = `${plural(g.total, 'earlier decision', 'earlier decisions')} about this plane, ${g.key}: ${split}`;
    out.push({ by: g.by, key: g.key, total: g.total, text, decisions: g.decisions });
  }
  return out;
}

// ---- codeshare: tailchain/graph.py marketed_note, ported -----------------------------------------------------------
const shortName = (name) => String(name ?? '').replace(/\s+(Inc\.?|Co\.?|Corp\.?)$/, '');
export function marketedNote(carrier, flight, row) {
  const c = String(carrier).toUpperCase();
  const name = shortName(row.marketing_name);
  const sold = name ? `${name} (${c})` : c;
  const op = row.operating;
  const opName = shortName(row.operating_name);
  const by = opName ? `${opName} (${op.slice(0, 2)})` : op.slice(0, 2);
  return { flight: `${c}${+flight}`, operated_as: op, leg_id: row.leg_id,
    text: `${c}${+flight} is sold by ${sold} and operated by ${by} as ${op}` };
}

// ---- "What this means for you" (never says anything is owed) -------------------------------------------------------
export const DOT_DASHBOARD = 'https://www.transportation.gov/airconsumer/airline-customer-service-dashboard';
export function forYou(decision) {
  if (decision === 'controllable') return { text: 'This delay was the airline’s own. Check what the airline commits to for delays it controls: ',
    link: { href: DOT_DASHBOARD, text: 'US DOT Airline Customer Service Dashboard' }, after: '.' };
  if (decision === 'not_controllable') return { text: 'Air traffic, weather and security delays are outside the airline’s control under DOT’s definitions.' };
  if (decision === 'untraceable') return { text: 'The data cannot tell whose delay this was.' };
  return null;
}
