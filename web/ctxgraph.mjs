// The graph card under the answer's headline: the walk's legs and what the store links to them, drawn from
// web/lib/context.mjs's layout (live Relate rows, or the precomputed rows of the same statements first). Every node is a
// stored node with its label; every line is a stored relationship with its type, except the Decision's, which TailChain
// derived (dashed).
import { fl, signed, programWord } from './lib/answer.mjs';

const NS = 'http://www.w3.org/2000/svg';
const TONE = { outside: ['#b45309', '#fffbeb', '#fde68a'], airline: ['#b91c1c', '#fef2f2', '#fecaca'],
  unknown: ['#52525b', '#f4f4f2', '#d4d4d8'], ok: ['#047857', '#ecfdf5', '#a7f3d0'] };
const AMBER = '#b45309';
const MONO = 'ui-monospace, "SF Mono", Menlo, monospace';
const SANS = 'Inter, system-ui, -apple-system, sans-serif';
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fit = (s, maxW, px) => { s = String(s ?? ''); const n = Math.floor(maxW / (px * 0.57)); return s.length <= n ? s : `${s.slice(0, Math.max(1, n - 1))}…`; };
const VERDICT = { controllable: 'The airline’s own', not_controllable: 'Not the airline’s', untraceable: 'Can’t tell' };
const VERDICT_SHORT = { controllable: 'Airline’s own', not_controllable: 'Not the airline', untraceable: 'Can’t tell' };

export function drawContext(host, insp, L, { W, tone, aircraft }) {
  const [rc, rw, rb] = TONE[tone] ?? TONE.unknown;
  const byId = new Map(L.nodes.map((n) => [n.id, n]));
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${L.width} ${L.height}`);
  svg.setAttribute('width', L.width);
  svg.setAttribute('height', L.height);
  svg.setAttribute('role', 'group');
  svg.setAttribute('aria-label', 'The answer as a graph: the flights, the aircraft, the airports and what the store links to them');
  svg.innerHTML = `<defs>${[['a', '#a1a1aa'], ['h', rc], ['m', AMBER], ['d', '#71717a']].map(([k, c]) =>
    `<marker id="cx-${k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`).join('')}</defs>`;
  const g = (tag, attrs, parent = svg) => {
    const el = document.createElementNS(NS, tag);
    for (const [a, v] of Object.entries(attrs)) if (v != null) el.setAttribute(a, v);
    parent.appendChild(el);
    return el;
  };
  const text = (x, y, str, attrs = {}, parent = svg) => {
    const t = g('text', { x, y, 'font-family': SANS, 'font-size': 12, fill: '#52525b', ...attrs }, parent);
    t.textContent = str;
    return t;
  };
  // relationship-type labels: small mono with a halo; a label that would sit on one already placed moves down a line
  const placed = [];
  const label = (x, y, str, attrs = {}) => {
    const size = attrs['font-size'] ?? (L.narrow ? 8.5 : 9.5);
    const w = String(str).length * size * 0.64, anchor = attrs['text-anchor'] ?? 'start';
    const left = anchor === 'middle' ? x - w / 2 : anchor === 'end' ? x - w : x;
    const hits = (yy) => placed.some((b) => left < b.r && left + w > b.l && yy - size < b.b && yy + 2 > b.t);
    const dy = [0, size + 3, -(size + 3), 2 * (size + 3)].find((d) => !hits(y + d)) ?? 0;
    placed.push({ l: left, r: left + w, t: y + dy - size, b: y + dy + 2 });
    return text(x, y + dy, str, { 'font-family': MONO, 'font-size': size, fill: '#a1a1aa',
      'paint-order': 'stroke', stroke: '#fff', 'stroke-width': 4, 'stroke-linejoin': 'round', 'letter-spacing': '0.02em', ...attrs });
  };
  const edgesG = g('g', { class: 'cx-edges' });
  const nodesG = g('g', { class: 'cx-nodes' });
  const legs = L.nodes.filter((n) => n.kind === 'Leg').sort((a, b) => a.order - b.order);

  // ---- relationships ----
  const flown = L.edges.filter((e) => e.type === 'FLOWN_BY');
  const ac = L.nodes.find((n) => n.kind === 'Aircraft');
  if (ac && flown.length) {
    if (L.narrow) {
      const ends = flown.map((e) => byId.get(e.from)).filter(Boolean);
      const yEnd = Math.max(...ends.map((l) => l.y + l.h / 2));
      g('path', { d: `M6 ${ac.y + ac.h} V ${yEnd}`, fill: 'none', stroke: '#d4d4d8', 'stroke-width': 1.25 }, edgesG);
      for (const l of ends) g('path', { d: `M6 ${l.y + l.h / 2} H ${l.x - 2}`, stroke: '#d4d4d8', 'stroke-width': 1.25, 'marker-end': 'url(#cx-a)' }, edgesG);
      label(20, ac.y + ac.h + 11, 'FLOWN_BY', { 'font-size': 7.5 });
    } else {
      flown.forEach((e) => {
        const l = byId.get(e.from);
        if (!l) return;
        const sx = ac.x + ac.w * ((l.order + 1) / (legs.length + 1)), sy = ac.y + ac.h;
        const ex = l.x + l.w * 0.4, ey = l.y - 2;
        g('path', { d: `M${ex} ${ey} C ${ex} ${ey - 40}, ${sx} ${sy + 34}, ${sx} ${sy + 1}`, fill: 'none', stroke: '#d4d4d8',
          'stroke-width': 1.25, 'marker-end': 'url(#cx-a)' }, edgesG);
      });
      label(ac.x + ac.w + 8, ac.y + ac.h + 14, 'FLOWN_BY', { 'text-anchor': 'start' });
    }
  }
  for (const e of L.edges.filter((x) => x.type === 'NEXT_ON_TAIL')) {
    const a = byId.get(e.from), b = byId.get(e.to);
    const hot = e.hot ? rc : '#a1a1aa';
    const turn = e.turn != null ? `${e.turn} min turn` : '';
    const passed = e.passed != null ? `${e.passed} min passed on` : '';
    if (L.narrow) {
      const x = a.x + 26;
      g('line', { x1: x, y1: a.y + a.h, x2: x, y2: b.y - 2, stroke: hot, 'stroke-width': 2, 'marker-end': `url(#cx-${e.hot ? 'h' : 'a'})` }, edgesG);
      label(x + 10, a.y + a.h + 16, 'NEXT_ON_TAIL', { fill: '#71717a' });
      if (turn) text(x + 10, a.y + a.h + 31, turn, { 'font-size': 11 });
      if (passed) text(x + 10, a.y + a.h + 45, passed, { 'font-size': 11, fill: e.hot ? rc : '#71717a', 'font-weight': 600 });
    } else {
      const y = a.y + a.h / 2, mx = (a.x + a.w + b.x) / 2;
      g('line', { x1: a.x + a.w, y1: y, x2: b.x - 2, y2: y, stroke: hot, 'stroke-width': 2, 'marker-end': `url(#cx-${e.hot ? 'h' : 'a'})` }, edgesG);
      label(mx, y - 8, 'NEXT_ON_TAIL', { 'text-anchor': 'middle', fill: '#71717a' });
      if (turn) text(mx, y + 17, turn, { 'text-anchor': 'middle', 'font-size': 11 });
      if (passed) text(mx, y + 31, passed, { 'text-anchor': 'middle', 'font-size': 11, fill: e.hot ? rc : '#71717a', 'font-weight': 600 });
    }
  }
  const FRAC = { FROM: 0.22, TO: 0.78, WAITED_DURING: 0.46, UNDER_ADVISORY: 0.4, DEPARTS_IN: 0.6, ARRIVES_IN: 0.6 };
  const bandEnd = (b, sx, sy) => {
    if (b.kind === 'Airport') {
      const cx = L.narrow ? b.x + b.r : b.x + b.w / 2, cy = L.narrow ? b.y + b.h / 2 : b.y + b.r;
      const dx = sx - cx, dy = sy - cy, k = (b.r + 3) / Math.hypot(dx, dy);
      return [cx + dx * k, cy + dy * k];
    }
    return L.narrow ? [b.x - 2, Math.min(b.y + b.h - 10, Math.max(b.y + 10, sy))]
      : [Math.min(b.x + b.w - 14, Math.max(b.x + 14, sx)), b.y - 2];
  };
  const once = new Set();   // the relationship types drawn (a phone names them in a key under the graph)
  for (const e of L.edges.filter((x) => FRAC[x.type] != null)) {
    const l = byId.get(e.from), b = byId.get(e.to);
    if (!l || !b) continue;
    const f = FRAC[e.type];
    const [sx, sy] = L.narrow ? [l.x + l.w, l.y + l.h * f] : [l.x + l.w * f, l.y + l.h];
    const [ex, ey] = bandEnd(b, sx, sy);
    const adv = b.kind === 'Advisory';
    g('line', { x1: sx, y1: sy, x2: ex, y2: ey, stroke: adv ? AMBER : '#c4c4ca', 'stroke-width': adv ? 1.75 : 1.1,
      'marker-end': `url(#cx-${adv ? 'm' : 'a'})` }, edgesG);
    once.add(e.type);
    if (L.narrow) continue;   // no room on a phone: the key under the graph names these relationships
    const str = e.type === 'WAITED_DURING' && e.overlap != null ? `WAITED_DURING {overlap_min: ${e.overlap}}` : e.type;
    // near the leg, where its edges are still apart; the advisory's beside the arrow's lower half
    const at = adv ? 0.62 : 0.34;
    const ax = sx + (ex - sx) * at, ay = sy + (ey - sy) * at;
    const right = adv || ex >= sx;
    label(ax + (right ? 6 : -4), ay + 3, str, { 'text-anchor': right ? 'start' : 'end', fill: adv ? AMBER : '#a1a1aa' });
  }
  const dec = L.nodes.find((n) => n.kind === 'Decision');
  for (const e of L.edges.filter((x) => x.type === 'ABOUT' || x.type === 'ROOTED_AT')) {
    const l = byId.get(e.to);
    if (!dec || !l) continue;
    const col = e.type === 'ROOTED_AT' ? rc : '#71717a';
    const attrs = { fill: 'none', stroke: col, 'stroke-width': 1.5, 'stroke-dasharray': '5 4', 'marker-end': `url(#cx-${e.type === 'ROOTED_AT' ? 'h' : 'd'})` };
    if (L.narrow) {
      const sy = dec.y + (e.type === 'ABOUT' ? dec.h * 0.7 : dec.h * 0.3), ex = l.x + l.w + 2, ey = l.y + l.h * (e.type === 'ABOUT' ? 0.62 : 0.5);
      g('path', { d: `M${dec.x} ${sy} C ${dec.x - 22} ${sy}, ${ex + 22} ${ey}, ${ex} ${ey}`, ...attrs }, edgesG);
      once.add(e.type);
    } else if (e.type === 'ROOTED_AT' && e.long) {
      const sx = dec.x + 26, sy = dec.y - 1, ex = l.x + l.w * 0.16, ey = l.y - 2, cy = dec.y - 38;
      g('path', { d: `M${sx} ${sy} C ${sx} ${cy}, ${ex} ${cy}, ${ex} ${ey}`, ...attrs }, edgesG);
      label(ex + 8, dec.y - 10, 'ROOTED_AT', { 'text-anchor': 'start', fill: col });
    } else {
      const fx = e.type === 'ABOUT' ? 0.74 : 0.9;
      const sx = dec.x + dec.w * (e.type === 'ABOUT' ? 0.5 : 0.75), sy = dec.y + dec.h, ex = l.x + l.w * fx, ey = l.y - 2;
      g('path', { d: `M${sx} ${sy} L ${ex} ${ey}`, ...attrs }, edgesG);
      label((sx + ex) / 2 + 6, (sy + ey) / 2 + 3, e.type, { 'text-anchor': 'start', fill: col });
    }
  }
  // the agents' Judgments (the Judgment Ledger): ON the Decision, CITES_LEG the shown legs it relied on; dashed, derived
  const judged = L.nodes.filter((n) => n.kind === 'Judgment');
  let citesLabel = false;
  for (const e of L.edges.filter((x) => x.type === 'ON' || x.type === 'CITES_LEG')) {
    const j = byId.get(e.from), to = byId.get(e.to);
    if (!j || !to) continue;
    const i = judged.indexOf(j);
    once.add(e.type);
    if (e.type === 'ON') {
      const attrs = { fill: 'none', stroke: '#71717a', 'stroke-width': 1.4, 'stroke-dasharray': '5 4', 'marker-end': 'url(#cx-d)' };
      if (L.narrow) {
        const lane = to.x + to.w - 5;
        g('path', { d: `M${j.x + j.w} ${j.y + j.h / 2} H ${lane} V ${to.y + to.h + 2}`, ...attrs }, edgesG);
      } else {
        const sx = j.x + j.w / 2, ex = Math.min(to.x + to.w - 16, Math.max(to.x + 16, sx));
        g('path', { d: `M${sx} ${j.y + j.h} L ${ex} ${to.y - 2}`, ...attrs }, edgesG);
        if (i === 0) label((sx + ex) / 2 + 6, (j.y + j.h + to.y) / 2 + 3, 'ON', { 'text-anchor': 'start', fill: '#71717a' });
      }
    } else {
      const attrs = { fill: 'none', stroke: '#a1a1aa', 'stroke-width': 1, 'stroke-dasharray': '2 3', 'marker-end': 'url(#cx-a)' };
      if (L.narrow) {
        const sy = j.y + j.h * 0.5, ex = to.x + to.w + 2, ey = to.y + to.h * (0.2 + 0.12 * i);
        g('path', { d: `M${j.x} ${sy} C ${j.x - 26} ${sy}, ${ex + 26} ${ey}, ${ex} ${ey}`, ...attrs }, edgesG);
      } else {
        const sx = j.x + j.w * (0.2 + 0.1 * i), sy = j.y + j.h, ex = to.x + to.w * (0.06 + 0.06 * i), ey = to.y - 2;
        g('path', { d: `M${sx} ${sy} C ${sx} ${sy + 60}, ${ex} ${ey - 70}, ${ex} ${ey}`, ...attrs }, edgesG);
        if (!citesLabel) { citesLabel = true; label(sx - 6, sy + 14, 'CITES_LEG', { 'text-anchor': 'end' }); }
      }
    }
  }

  // ---- nodes ----
  for (const n of L.nodes) {
    const grp = g('g', { class: `cx-node cx-${n.kind.toLowerCase()}`, tabindex: 0, role: 'button' }, nodesG);
    const aria = drawNode(n);
    grp.setAttribute('aria-label', aria);
    const show = () => { insp.innerHTML = inspect(n, W, aircraft); };
    grp.addEventListener('click', show);
    grp.addEventListener('focus', show);
    function drawNode(x) {
      if (x.kind === 'Leg') {
        const r = x.row;
        const st = x.role === 'root' ? { fill: rw, stroke: rc, sw: 2 } : x.role === 'asked' ? { fill: '#fff', stroke: '#111113', sw: 2 }
          : x.role === 'inh' ? { fill: '#fff', stroke: rb, sw: 1.5 } : { fill: '#fafaf9', stroke: '#d4d4d8', sw: 1 };
        if (x.role === 'root') g('rect', { x: x.x - 4, y: x.y - 4, width: x.w + 8, height: x.h + 8, rx: 15, fill: 'none', stroke: rw, 'stroke-width': 3 }, grp);
        g('rect', { x: x.x, y: x.y, width: x.w, height: x.h, rx: 12, fill: st.fill, stroke: st.stroke, 'stroke-width': st.sw }, grp);
        text(x.x + 12, x.y + 19, `:Leg ${fl(r)}`, { 'font-family': MONO, 'font-size': 11, fill: x.role === 'root' ? rc : '#71717a', 'font-weight': x.role === 'root' ? 600 : 400 }, grp);
        text(x.x + 12, x.y + 39, `${r.origin} → ${r.dest}`, { 'font-size': L.narrow ? 13 : 14.5, 'font-weight': 600, fill: '#111113' }, grp);
        const fig = r.cancelled ? 'cnx' : r.arr_delay == null ? 'div' : signed(r.arr_delay);
        text(x.x + x.w - 12, x.y + 39, fig, { 'text-anchor': 'end', 'font-family': MONO, 'font-size': L.narrow ? 12 : 13, 'font-weight': 700, fill: x.role === 'root' ? rc : '#111113' }, grp);
        const tag = { root: 'ROOT', asked: 'ASKED', end: 'TRACE ENDS', inh: 'PASSED IT ON' }[x.role];
        text(x.x + 12, x.y + x.h - 9, tag, { 'font-size': 9.5, 'letter-spacing': '0.08em', 'font-weight': 700, fill: x.role === 'root' ? rc : x.role === 'inh' ? '#a1a1aa' : '#71717a' }, grp);
        return `:Leg ${fl(r)}, ${W.city(r.origin)} to ${W.city(r.dest)}, ${fig} min, ${tag.toLowerCase()}`;
      }
      if (x.kind === 'Aircraft') {
        g('rect', { x: x.x, y: x.y, width: x.w, height: x.h, rx: x.h / 2, fill: '#f4f4f2', stroke: '#d4d4d8', 'stroke-width': 1 }, grp);
        const tail = x.props?.tail ?? '';
        const model = [aircraft?.model].filter(Boolean).join(' ');
        text(x.x + 18, x.y + (L.narrow ? 17 : 19), ':Aircraft', { 'font-family': MONO, 'font-size': 10.5, fill: '#71717a' }, grp);
        text(x.x + 18, x.y + (L.narrow ? 33 : 36), tail, { 'font-size': 14, 'font-weight': 700, fill: '#111113' }, grp);
        if (model) text(x.x + x.w - 16, x.y + (L.narrow ? 33 : 36), fit(model, x.w - 100, 11.5), { 'text-anchor': 'end', 'font-size': 11.5, fill: '#71717a' }, grp);
        return `:Aircraft ${tail}${model ? `, ${model}` : ''}`;
      }
      if (x.kind === 'Airport') {
        const iata = x.props?.iata ?? '';
        const city = W.city(iata);
        const cx = L.narrow ? x.x + x.r : x.x + x.w / 2, cy = L.narrow ? x.y + x.h / 2 : x.y + x.r;
        g('circle', { cx, cy, r: x.r, fill: '#fff', stroke: '#a1a1aa', 'stroke-width': 1.25 }, grp);
        text(cx, cy + 4, iata, { 'text-anchor': 'middle', 'font-family': MONO, 'font-size': L.narrow ? 10 : 11, 'font-weight': 700, fill: '#111113' }, grp);
        if (L.narrow) text(x.x + 2 * x.r + 8, cy + 4, fit(city, x.w - 2 * x.r - 10, 12), { 'font-size': 12, fill: '#52525b' }, grp);
        else text(cx, x.y + 2 * x.r + 17, city, { 'text-anchor': 'middle', 'font-size': 12, fill: '#52525b' }, grp);
        return `:Airport ${iata}, ${city}`;
      }
      if (x.kind === 'Advisory') {
        const a = x.props ?? {};
        g('rect', { x: x.x, y: x.y, width: x.w, height: x.h, rx: 10, fill: '#fffbeb', stroke: '#fde68a', 'stroke-width': 1.5 }, grp);
        text(x.x + 12, x.y + 18, `:Advisory ${a.num ?? ''}`.trim(), { 'font-family': MONO, 'font-size': 10.5, fill: AMBER }, grp);
        const what = `FAA ${a.type === 'GDP' ? 'delay program' : 'ground stop'}`;
        text(x.x + 12, x.y + 37, fit(L.narrow ? (a.type === 'GDP' ? 'Delay program' : 'Ground stop') : `${what} · ${a.ctl_element ?? ''}`, x.w - 20, 13.5), { 'font-size': 13.5, 'font-weight': 600, fill: '#111113' }, grp);
        const ov = L.edges.find((e) => e.to === x.id && e.overlap != null)?.overlap;
        const when = `${W.clock(a.start_utc, a.ctl_element)}–${W.clock(a.end_utc, a.ctl_element)}`;
        if (L.narrow) text(x.x + 12, x.y + 50, fit(`${a.ctl_element ?? ''}${ov != null ? ` · ${ov} min` : ''}`, x.w - 20, 11), { 'font-size': 11, fill: '#71717a' }, grp);
        else text(x.x + x.w - 12, x.y + 18, when, { 'text-anchor': 'end', 'font-size': 11, fill: '#92400e' }, grp);
        return `:Advisory ${a.num ?? ''}, FAA ${programWord(a.type)} at ${a.ctl_element ?? ''}, ${when}`;
      }
      if (x.kind === 'Bank') {
        const b = x.props ?? {};
        g('rect', { x: x.x, y: x.y, width: x.w, height: x.h, rx: 10, fill: '#f4f4f2', stroke: '#d4d4d8', 'stroke-width': 1 }, grp);
        text(x.x + 12, x.y + 18, ':Bank', { 'font-family': MONO, 'font-size': 10.5, fill: '#71717a' }, grp);
        text(x.x + 12, x.y + 37, fit(L.narrow ? `${b.carrier} hub bank` : `${b.carrier} hub bank, ${b.airport}`, x.w - 20, 13), { 'font-size': 13, 'font-weight': 600, fill: '#111113' }, grp);
        if (L.narrow) text(x.x + 12, x.y + 50, fit(`${b.airport} · ${W.clock(b.dep_first_utc, b.airport)}`, x.w - 20, 11), { 'font-size': 11, fill: '#71717a' }, grp);
        if (!L.narrow) text(x.x + x.w - 12, x.y + 18, `${W.clock(b.dep_first_utc, b.airport)}–${W.clock(b.dep_last_utc, b.airport)}`, { 'text-anchor': 'end', 'font-size': 11, fill: '#71717a' }, grp);
        return `:Bank, ${b.carrier} departures at ${b.airport} from ${W.clock(b.dep_first_utc, b.airport)}`;
      }
      if (x.kind === 'Judgment') {   // an agent's Judgment: derived, dashed like the Decision
        const p = x.props;
        const col = { controllable: '#b91c1c', not_controllable: '#b45309' }[p.verdict] ?? '#52525b';
        g('rect', { x: x.x, y: x.y, width: x.w, height: x.h, rx: 10, fill: '#fafaf9', stroke: col, 'stroke-width': 1.25, 'stroke-dasharray': '6 4' }, grp);
        const conf = Number(p.confidence).toFixed(2);
        if (L.narrow) {   // a phone's band is narrow: who and how sure on top, the verdict below
          text(x.x + 9, x.y + 17, fit(`${p.by} · ${conf}`, x.w - 16, 10), { 'font-family': MONO, 'font-size': 10, fill: '#71717a' }, grp);
          text(x.x + 9, x.y + 37, fit(VERDICT_SHORT[p.verdict] ?? p.verdict, x.w - 14, 12), { 'font-size': 12, 'font-weight': 700, fill: col }, grp);
        } else {
          text(x.x + 10, x.y + 17, fit(`:Judgment · ${p.by}`, x.w - 20, 10.5), { 'font-family': MONO, 'font-size': 10.5, fill: '#71717a' }, grp);
          text(x.x + 10, x.y + 37, fit(VERDICT[p.verdict] ?? p.verdict, x.w - 64, 13.5), { 'font-size': 13.5, 'font-weight': 700, fill: col }, grp);
          text(x.x + x.w - 10, x.y + 37, conf, { 'text-anchor': 'end', 'font-family': MONO, 'font-size': 11.5, fill: '#52525b' }, grp);
        }
        return `:Judgment by ${p.by}: ${VERDICT[p.verdict] ?? p.verdict}, confidence ${p.confidence}${p.verdict !== p.tailchain ? ', overrides TailChain' : ''}`;
      }
      // Decision: derived by TailChain, dashed
      const p = x.props;
      const col = { controllable: '#b91c1c', not_controllable: '#b45309' }[p.verdict] ?? '#52525b';
      g('rect', { x: x.x, y: x.y, width: x.w, height: x.h, rx: 12, fill: '#fff', stroke: col, 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }, grp);
      text(x.x + 12, x.y + 18, L.narrow ? ':Decision' : ':Decision · derived', { 'font-family': MONO, 'font-size': 10.5, fill: '#71717a' }, grp);
      text(x.x + 12, x.y + 38, fit((L.narrow ? VERDICT_SHORT : VERDICT)[p.verdict] ?? p.verdict, x.w - 20, L.narrow ? 12 : 14.5), { 'font-size': L.narrow ? 12.5 : 14.5, 'font-weight': 700, fill: col }, grp);
      text(x.x + 12, x.y + 53, fit(L.narrow ? 'derived' : 'TailChain’s verdict, not BTS data', x.w - 20, 11), { 'font-size': 11, fill: '#71717a' }, grp);
      return `:Decision, derived by TailChain: ${VERDICT[p.verdict] ?? p.verdict}`;
    }
  }
  const kids = [svg];
  if (L.narrow) {
    const key = document.createElement('p');
    key.className = 'cx-nkey';
    const say = { FROM: 'FROM / TO: airports', TO: null, WAITED_DURING: 'WAITED_DURING: FAA advisory', UNDER_ADVISORY: 'UNDER_ADVISORY: FAA advisory',
      DEPARTS_IN: 'DEPARTS_IN / ARRIVES_IN: hub bank', ARRIVES_IN: null, ABOUT: 'ABOUT / ROOTED_AT (dashed): TailChain’s Decision', ROOTED_AT: null,
      ON: 'ON (dashed): an agent’s Judgment of the Decision', CITES_LEG: 'CITES_LEG (dotted): a flight the agent relied on' };
    const parts = [...once].map((t) => say[t] ?? (t === 'TO' && !once.has('FROM') ? 'TO: airport' : t === 'ARRIVES_IN' && !once.has('DEPARTS_IN') ? 'ARRIVES_IN: hub bank'
      : t === 'ROOTED_AT' && !once.has('ABOUT') ? 'ROOTED_AT: TailChain’s Decision' : null)).filter(Boolean);
    key.innerHTML = `Lines to the right, by type: ${parts.map((p) => `<code>${esc(p.split(':')[0])}</code>${esc(p.slice(p.indexOf(':')))}`).join(' · ')}`;
    if (parts.length) kids.push(key);
  }
  host.replaceChildren(...kids);
}

function inspect(n, W, aircraft) {
  if (n.kind === 'Leg') {
    const r = n.row;
    return `<b>:Leg ${esc(fl(r))}</b> ${esc(W.city(r.origin))} → ${esc(W.city(r.dest))} · <code>${esc(r.leg_id)}</code> · due out ${esc(W.clock(r.sched_dep_utc, r.origin))}, arrived ${esc(signed(r.arr_delay) || 'n/a')} min`
      + (r.passed_min != null ? ` · turn after it ${r.turn_gap_min} min (minimum ${r.min_turn_min}), ${r.passed_min} min passed on` : '') + '.';
  }
  if (n.kind === 'Aircraft') return `<b>:Aircraft ${esc(n.props?.tail)}</b>${aircraft?.model ? ` · ${esc([aircraft.year_mfr, aircraft.model].filter(Boolean).join(' '))}` : ''}${aircraft?.operator ? ` · operated by ${esc(aircraft.operator)}` : ''}. Every flight here is <code>FLOWN_BY</code> it.`;
  if (n.kind === 'Airport') return `<b>:Airport ${esc(n.props?.iata)}</b> · ${esc(n.props?.name)}. Linked by <code>FROM</code> and <code>TO</code>.`;
  if (n.kind === 'Advisory') {
    const a = n.props ?? {};
    return `<b>:Advisory ${esc(a.id)}</b> · FAA ${esc(programWord(a.type))} for ${esc(a.ctl_element)}, ${esc(W.zulu(a.start_utc))}-${esc(W.zulu(a.end_utc))}${a.reason_category ? `, ${esc(String(a.reason_category).toLowerCase())}` : ''}. In force while the root flight waited: an association by a published rule, not a measured cause.`;
  }
  if (n.kind === 'Bank') {
    const b = n.props ?? {};
    return `<b>:Bank ${esc(b.id)}</b> · a wave of ${esc(b.carrier)} departures at ${esc(b.airport)}, ${esc(W.clock(b.dep_first_utc, b.airport))}-${esc(W.clock(b.dep_last_utc, b.airport))}. Your flight left in it (<code>DEPARTS_IN</code>).`;
  }
  if (n.kind === 'Judgment') {
    const p = n.props;
    return `<b>:Judgment ${esc(p.id)}</b> · derived: agent ${esc(p.by)} judged it ${esc(p.verdict)}, confidence ${esc(p.confidence)}${p.verdict !== p.tailchain ? `, overriding TailChain’s ${esc(p.tailchain)}` : ', as TailChain did'}. `
      + `<code>CITES_LEG</code> ${esc((p.legs ?? []).map((l) => `${l.carrier}${l.flight} ${l.origin} (${l.role})`).join(', '))}. Read from the store (judgments.cypher); its rationale is under “Judged by agents”.`;
  }
  const p = n.props;
  return `<b>:Decision ${esc(p.id)}</b> · derived: TailChain’s own verdict (${esc(p.verdict)}${p.cause ? `, ${esc(p.cause)}` : ''}${p.confidence ? `, confidence ${esc(p.confidence)}` : ''}), not BTS source data. `
    + (n.live ? 'Read from the store (decision.cypher).' : 'Computed in this page; the stored node loads with the rest of the graph.');
}
