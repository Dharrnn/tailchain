// "See it as a graph": the deciding path drawn from the walk's own rows (spec 10 §3, the opening only). Each :Leg is a
// node, NEXT_ON_TAIL edges carry the scheduled turn and the minutes passed on, the root takes its cause colour, the
// leg where the walk stopped (if any) is drawn faded, and the context the store links to the root hangs off it.
import { fl, signed, btsText, CAUSE_WORDS, programWord } from './lib/answer.mjs';

const NS = 'http://www.w3.org/2000/svg';
const TONE = { outside: ['#b45309', '#fffbeb', '#fde68a'], airline: ['#b91c1c', '#fef2f2', '#fecaca'],
  unknown: ['#52525b', '#f4f4f2', '#d4d4d8'], ok: ['#047857', '#ecfdf5', '#a7f3d0'] };
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

export function drawGraph(host, insp, { res, d, W, aircraft, advisory, tone }) {
  const path = res.path;
  const k = d.root ? d.root.hops_back : 0;
  // one leg beyond the root (where the walk stopped); with no root, the inbound where the trace ends
  const stopAt = Math.min(path.length - 1, k + 1);
  const legs = path.slice(0, stopAt + 1).reverse();          // oldest first
  const width = Math.max(320, Math.round(host.clientWidth || 900));
  const GAP = 120;
  const wideNW = Math.min(168, Math.floor((width - 40 - (legs.length - 1) * GAP) / legs.length));
  const narrow = width < 760 || wideNW < 112;
  const [rc, rw, rb] = TONE[tone] ?? TONE.unknown;
  const nodes = [];
  const edges = [];
  const NW = narrow ? Math.min(200, Math.floor(width * 0.48)) : wideNW;
  const NH = 62;
  const roleOf = (row) => (row.hops === 0 ? 'asked' : d.root && row.leg_id === d.root.leg_id ? 'root'
    : row.hops > k ? 'stop' : 'inh');
  legs.forEach((row, i) => {
    const step = Math.min((width - 40 - NW) / Math.max(1, legs.length - 1), NW + 250);
    const x0 = (width - (NW + step * (legs.length - 1))) / 2;
    const x = narrow ? 8 : x0 + i * step;
    const y = narrow ? 16 + i * 112 : 150;
    nodes.push({ id: row.leg_id, kind: 'Leg', role: roleOf(row), x, y, w: NW, h: NH, row,
      l1: `:Leg ${fl(row)}`, l2: `${row.origin} → ${row.dest}`,
      l3: row.cancelled ? 'cnx' : row.arr_delay == null ? 'div' : signed(row.arr_delay) });
  });
  for (let i = 0; i + 1 < legs.length; i++) {
    const u = legs[i], b = legs[i + 1];
    const stops = roleOf(u) === 'stop';
    edges.push({ from: u.leg_id, to: b.leg_id, type: 'NEXT_ON_TAIL', hot: !stops,
      label: 'NEXT_ON_TAIL', turn: `${u.turn_gap_min} min turn`,
      sub: u.passed_min == null ? '' : stops ? `${u.passed_min} passed: ${d.root ? 'walk stops' : 'trace ends'}` : `${u.passed_min} min passed on` });
  }
  const rootNode = nodes.find((n) => n.role === 'root') ?? nodes.find((n) => n.role === 'asked');
  const ctx = [];
  if (aircraft?.tail && !narrow) {
    const midX = width / 2 - 90;
    nodes.push({ id: 'ac', kind: 'Aircraft', role: 'ctx', x: midX, y: 24, w: 180, h: 50, l1: ':Aircraft', l2: aircraft.tail,
      props: aircraft });
    nodes.filter((n) => n.kind === 'Leg').forEach((n) => edges.push({ from: n.id, to: 'ac', type: 'FLOWN_BY', quiet: true }));
  }
  if (rootNode && d.root && rootNode.role === 'root') {
    const r = rootNode.row;
    const cx = narrow ? NW + 26 : Math.max(8, rootNode.x - 60);
    const cy = narrow ? rootNode.y : 300;
    nodes.push({ id: 'ap', kind: 'Airport', role: 'ctx', x: cx, y: cy, w: narrow ? width - NW - 34 : 150, h: 50,
      l1: ':Airport', l2: W.city(r.origin), props: { iata: r.origin, name: W.city(r.origin) } });
    edges.push({ from: rootNode.id, to: 'ap', type: 'FROM', label: 'FROM' });
    ctx.push('ap');
    if (advisory) {
      const ax = narrow ? cx : Math.min(width - 192, rootNode.x + rootNode.w / 2 + 70);
      const ay = narrow ? cy + 62 : cy;
      nodes.push({ id: 'adv', kind: 'Advisory', role: 'adv', x: ax, y: ay, w: narrow ? width - NW - 34 : 184, h: 50,
        l1: `:Advisory ${advisory.num ?? ''}`.trim(), l2: narrow ? `FAA ${advisory.type === 'GDP' ? 'GDP' : 'ground stop'}` : `FAA ${programWord(advisory.type)}, ${advisory.airport}`,
        l3: narrow && advisory.overlap > 0 ? `${advisory.overlap}m` : null, props: advisory });
      edges.push({ from: rootNode.id, to: 'adv', type: 'WAITED_DURING', hot: 'adv', label: advisory.overlap > 0 ? `WAITED_DURING {overlap_min: ${advisory.overlap}}` : 'in force while it waited' });
    }
  }
  const H = Math.max(...nodes.map((n) => n.y + n.h)) + (narrow ? 30 : 24);
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${H}`);
  svg.setAttribute('role', 'img');
  const legWords = legs.map((r) => `${fl(r)} ${r.origin} to ${r.dest} ${r.cancelled ? 'cancelled' : `${signed(r.arr_delay)} min`}`).join(', then ');
  svg.innerHTML = `<title>The walk back along the aircraft</title><desc>${esc(`Flights of one aircraft, oldest first, linked by NEXT_ON_TAIL: ${legWords}.${d.root ? ` The delay was traced back to ${d.root.leg_id}.` : ''}`)}</desc>
  <defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#71717a"/></marker>
  <marker id="arrhot" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="${rc}"/></marker></defs>`;
  const g = (tag, attrs, parent = svg) => {
    const el = document.createElementNS(NS, tag);
    for (const [a, v] of Object.entries(attrs)) el.setAttribute(a, v);
    parent.appendChild(el);
    return el;
  };
  const centre = (n) => [n.x + n.w / 2, n.y + n.h / 2];
  // edges first (under the nodes)
  for (const e of edges) {
    const a = byId.get(e.from), b = byId.get(e.to);
    if (!a || !b) continue;
    if (e.type === 'FLOWN_BY') {
      const [ax] = centre(a), [bx] = centre(b);
      g('path', { d: `M${ax} ${a.y} C ${ax} ${a.y - 36}, ${bx} ${b.y + b.h + 30}, ${bx} ${b.y + b.h}`, fill: 'none', stroke: '#e4e4e7', 'stroke-width': 1 });
      continue;
    }
    let x1, y1, x2, y2;
    if (e.type === 'NEXT_ON_TAIL') {
      if (narrow) { x1 = a.x + 40; y1 = a.y + a.h; x2 = b.x + 40; y2 = b.y - 2; }
      else { x1 = a.x + a.w; y1 = a.y + a.h / 2; x2 = b.x - 2; y2 = b.y + b.h / 2; }
    } else if (narrow) { x1 = a.x + a.w; y1 = a.y + a.h / 2; x2 = b.x - 2; y2 = b.y + b.h / 2; }
    else { [x1] = centre(a); y1 = a.y + a.h; [x2] = centre(b); y2 = b.y - 2; }
    const hot = e.hot === 'adv' ? '#b45309' : e.hot ? rc : '#a1a1aa';
    g('line', { x1, y1, x2, y2, stroke: hot, 'stroke-width': e.hot ? 2 : 1.25, 'marker-end': `url(#${e.hot ? 'arrhot' : 'arr'})`,
      'stroke-dasharray': e.type === 'NEXT_ON_TAIL' && !e.hot ? '4 4' : 'none' });
    const mono = 'ui-monospace, SF Mono, Menlo, monospace';
    const txt = (x, y, str, attrs = {}) => {
      const t = g('text', { x, y, 'font-family': mono, 'font-size': 10.5, fill: '#71717a', 'paint-order': 'stroke', stroke: '#fff', 'stroke-width': 4, ...attrs });
      t.textContent = str;
      return t;
    };
    if (e.type === 'NEXT_ON_TAIL') {
      const anchor = narrow ? 'start' : 'middle';
      const lx = narrow ? x1 + 14 : (x1 + x2) / 2;
      const ly = narrow ? (y1 + y2) / 2 - 12 : y1 - 9;
      txt(lx, ly, e.label, { 'text-anchor': anchor });
      txt(lx, narrow ? ly + 14 : y1 + 19, e.turn, { 'text-anchor': anchor, fill: '#52525b', 'font-family': 'system-ui, sans-serif', 'font-size': 11.5 });
      if (e.sub) txt(lx, narrow ? ly + 28 : y1 + 34, e.sub, { 'text-anchor': anchor, fill: e.hot ? rc : '#71717a', 'font-weight': e.hot ? 600 : 400, 'font-family': 'system-ui, sans-serif', 'font-size': 11.5 });
    } else if (e.label && !narrow) {
      const f = e.type === 'FROM' ? 0.5 : 0.62;
      const lx = x1 + (x2 - x1) * f + (narrow ? 0 : e.type === 'FROM' ? -8 : 8);
      const ly = y1 + (y2 - y1) * f + (narrow ? -6 : 0);
      txt(lx, ly, e.label, { 'text-anchor': narrow ? 'start' : e.type === 'FROM' ? 'end' : 'start', fill: e.hot === 'adv' ? '#b45309' : '#71717a' });
    }
  }
  for (const n of nodes) {
    const grp = g('g', { class: 'gnode', tabindex: 0, role: 'button', 'aria-label': `${n.l1} ${n.l2}${n.l3 ? `, ${n.l3}` : ''}` });
    const style = n.role === 'root' ? { fill: rw, stroke: rc, sw: 2 } : n.role === 'asked' ? { fill: '#fff', stroke: '#111113', sw: 2 }
      : n.role === 'inh' ? { fill: '#fff', stroke: rb, sw: 1.5 } : n.role === 'adv' ? { fill: '#fffbeb', stroke: '#fde68a', sw: 1.5 }
        : n.role === 'stop' ? { fill: '#fafaf9', stroke: '#d4d4d8', sw: 1 } : { fill: '#fafaf9', stroke: '#d4d4d8', sw: 1 };
    g('rect', { x: n.x, y: n.y, width: n.w, height: n.h, rx: 12, fill: style.fill, stroke: style.stroke, 'stroke-width': style.sw }, grp);
    if (n.role === 'root') g('rect', { x: n.x - 4, y: n.y - 4, width: n.w + 8, height: n.h + 8, rx: 15, fill: 'none', stroke: rw, 'stroke-width': 3 }, grp);
    const t1 = g('text', { x: n.x + 12, y: n.y + 20, 'font-family': 'ui-monospace, SF Mono, Menlo, monospace', 'font-size': 11.5, fill: n.role === 'root' ? rc : '#71717a', 'font-weight': n.role === 'root' ? 600 : 400 }, grp);
    t1.textContent = n.l1;
    const t2 = g('text', { x: n.x + 12, y: n.y + 39, 'font-size': 14, 'font-weight': 600, fill: n.role === 'stop' ? '#71717a' : '#111113', 'font-family': 'system-ui, -apple-system, sans-serif' }, grp);
    t2.textContent = n.l2;
    if (n.l3) {
      const t3 = g('text', { x: n.x + n.w - 12, y: n.y + 39, 'text-anchor': 'end', 'font-family': 'ui-monospace, SF Mono, Menlo, monospace', 'font-size': 13, 'font-weight': 700,
        fill: n.role === 'root' ? rc : n.role === 'stop' ? '#a1a1aa' : '#111113' }, grp);
      t3.textContent = n.l3;
    }
    const tag = n.role === 'root' ? 'ROOT' : n.role === 'asked' ? 'ASKED' : n.role === 'stop' ? (d.root ? 'WALK STOPS' : 'TRACE ENDS') : '';
    if (tag) {
      const tt = g('text', { x: n.x + 12, y: n.y + n.h - 8, 'font-size': 9.5, 'letter-spacing': '0.08em', 'font-weight': 700, fill: n.role === 'root' ? rc : '#71717a', 'font-family': 'system-ui, sans-serif' }, grp);
      tt.textContent = tag;
    }
    const show = () => { insp.innerHTML = inspect(n, d, legs, W); };
    grp.addEventListener('click', show);
    grp.addEventListener('focus', show);
  }
  host.replaceChildren(svg);
}

function inspect(n, d, legs, W) {
  if (n.kind === 'Leg') {
    const r = n.row;
    const by = r.hops === 0 ? 'its id (the flight asked about, an index seek)' : `NEXT_ON_TAIL, walking back from ${fl(legs[legs.length - 1])}, ${r.hops} hop${r.hops > 1 ? 's' : ''}`;
    const cw = n.role === 'root' && d.root ? (CAUSE_WORDS[d.root.cause] ?? CAUSE_WORDS.unknown).label : null;
    return `<b>${esc(fl(r))} ${esc(W.city(r.origin))} → ${esc(W.city(r.dest))}</b> · <code>${esc(r.leg_id)}</code> · arrived ${esc(signed(r.arr_delay) || 'n/a')} min · BTS: ${esc(btsText(r))}`
      + (r.passed_min != null ? ` · turn ${r.turn_gap_min} min, minimum ${r.min_turn_min}, ${r.absorbed_min} absorbed, ${r.passed_min} passed on` : '')
      + (cw ? ` · <b>${esc(cw)}</b>: where the walk stops` : '') + `. Reached by ${esc(by)}.`;
  }
  if (n.kind === 'Aircraft') return `<b>:Aircraft ${esc(n.l2)}</b>${n.props?.model ? ` · ${esc(n.props.year_mfr ?? '')} ${esc(n.props.mfr ?? '')} ${esc(n.props.model)}` : ''}. Reached by FLOWN_BY, from each flight.`;
  if (n.kind === 'Airport') return `<b>:Airport ${esc(n.props.iata)}</b> · ${esc(n.props.name)}. Reached by FROM, the root flight’s origin.`;
  if (n.kind === 'Advisory') {
    const a = n.props;
    return `<b>FAA ${esc(programWord(a.type))} ${esc(a.advisory ?? '')}</b> for ${esc(a.airport)}, ${esc(String(a.start_utc).slice(11, 16))}Z-${esc(String(a.end_utc).slice(11, 16))}Z${a.reason ? `, ${esc(a.reason)}` : ''}${a.origin_artcc ? `; scope ${a.origin_in_scope ? 'included' : 'did not include'} ${esc(a.origin_artcc)}` : ''}. In force while the root flight waited: an association by a published rule, not a measured cause.`;
  }
  return '';
}
