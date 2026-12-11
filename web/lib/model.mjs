// The replay and blast radius model (spec 09 §6.6): the point-in-time status rule, the knock-on story at a time, the
// hand-written Albers projection and the blast radius tallies. Pure: no DOM, testable in Node. web/map.mjs draws them.

export function absMin(s) {
  if (!s) return null;
  return Date.parse(s.length === 16 ? `${s}:00Z` : `${s}Z`) / 60000;
}

// 'YYYY-MM-DDTHH:MM...' -> 'HH:MM'
export function hhmm(s) {
  return s ? s.slice(11, 16) : '';
}

// Status of a leg at absolute minute t, using only what is known then:
// a cancellation is known at scheduled departure; a delay at actual departure.

export function statusAt(leg, t) {
  const sched = absMin(leg.sched_dep_utc);
  if (leg.cancelled) return sched <= t ? 'cancelled' : 'scheduled';
  const dep = absMin(leg.dep_utc) ?? sched + (leg.dep_delay ?? 0);
  if (dep > t) return 'scheduled';
  const d = leg.dep_delay ?? 0;
  return d >= 60 ? 'late60' : d >= 15 ? 'late15' : 'ontime';
}

// ---- map projection: Albers equal-area conic, hand-written (no deps) ----
// Standard parallels 29.5 and 45.5 N, origin 37.5 N 96 W (the usual CONUS constants).
const RAD = Math.PI / 180;
const PHI1 = 29.5 * RAD, PHI2 = 45.5 * RAD, PHI0 = 37.5 * RAD, LAM0 = -96 * RAD;
const N_CONE = (Math.sin(PHI1) + Math.sin(PHI2)) / 2;
const C_CONE = Math.cos(PHI1) ** 2 + 2 * N_CONE * Math.sin(PHI1);
const RHO0 = Math.sqrt(C_CONE - 2 * N_CONE * Math.sin(PHI0)) / N_CONE;
function albers(lat, lon) {
  const rho = Math.sqrt(C_CONE - 2 * N_CONE * Math.sin(lat * RAD)) / N_CONE;
  const theta = N_CONE * (lon * RAD - LAM0);
  return { x: rho * Math.sin(theta), y: RHO0 - rho * Math.cos(theta) };
}

// Fit a lat/lon box into a W x H viewBox (with a margin), preserving the projection's aspect.
export function makeProjector(lat0, lat1, lon0, lon1, W, H, margin = 12) {
  const pts = [];
  for (let la = lat0; la <= lat1 + 1e-9; la += (lat1 - lat0) / 40) {
    for (let lo = lon0; lo <= lon1 + 1e-9; lo += (lon1 - lon0) / 40) pts.push(albers(la, lo));
  }
  const xmin = Math.min(...pts.map((p) => p.x)), xmax = Math.max(...pts.map((p) => p.x));
  const ymin = Math.min(...pts.map((p) => p.y)), ymax = Math.max(...pts.map((p) => p.y));
  const s = Math.min((W - 2 * margin) / (xmax - xmin), (H - 2 * margin) / (ymax - ymin));
  const ox = (W - s * (xmax - xmin)) / 2, oy = (H - s * (ymax - ymin)) / 2;
  const fn = (lat, lon) => {
    const p = albers(lat, lon);
    return { x: ox + (p.x - xmin) * s, y: oy + (ymax - p.y) * s };
  };
  fn.scale = s;
  fn.W = W;
  fn.H = H;
  fn.bounds = { lat0, lat1, lon0, lon1 };
  return fn;
}

// The continental US map (viewBox 960 x 540) and a Northeast corridor inset.
export const US_MAP = makeProjector(24, 50, -125, -66, 960, 540);
export const NE_INSET = makeProjector(38.4, 43.1, -80.6, -69.6, 320, 240, 10);
export const project = US_MAP; // the projector itself (it carries W and H for frame checks)

export function continentalRows(rows, byIata) {
  const inside = (p) => p.x >= 0 && p.y >= 0 && p.x <= US_MAP.W && p.y <= US_MAP.H;
  return rows.filter((r) => {
    const o = byIata.get(r.origin), d = byIata.get(r.dest);
    return Boolean(o && d) && inside(US_MAP(o.lat, o.lon)) && inside(US_MAP(d.lat, d.lon));
  });
}

// ---- the knock-on story at time t (shared by the page and precompute.mjs) ----
// Knock-on: a leg whose previous leg on the same aircraft was cancelled or 60+ min late (known at t),
// and which is itself cancelled or 15+ min late (known at t). Source: that previous leg.
export function groupByTail(rows) {
  const byTail = new Map();
  for (const r of rows) {
    if (!r.tail) continue; // no aircraft, no rotation
    if (!byTail.has(r.tail)) byTail.set(r.tail, []);
    byTail.get(r.tail).push(r);
  }
  for (const legs of byTail.values()) legs.sort((a, b) => absMin(a.sched_dep_utc) - absMin(b.sched_dep_utc));
  return byTail;
}

export function replayState(rows, byTail, t) {
  const status = new Map();
  const tally = { cancelled: 0, late60: 0, late15: 0 };
  for (const r of rows) {
    const s = statusAt(r, t);
    status.set(r.leg_id, s);
    if (s in tally) tally[s] += 1;
  }
  const knock = new Map(); // leg_id -> source leg row
  const chains = [];
  for (const [tail, legs] of byTail) {
    let run = null;
    for (let i = 1; i < legs.length; i++) {
      const prev = status.get(legs[i - 1].leg_id), cur = status.get(legs[i].leg_id);
      const isKnock = (prev === 'cancelled' || prev === 'late60') && (cur === 'cancelled' || cur === 'late60' || cur === 'late15');
      if (isKnock) {
        knock.set(legs[i].leg_id, legs[i - 1]);
        if (!run) run = { tail, source: legs[i - 1], legs: [] };
        run.legs.push(legs[i]);
      } else if (run) {
        chains.push(run);
        run = null;
      }
    }
    if (run) chains.push(run);
  }
  chains.sort((a, b) => b.legs.length - a.legs.length || absMin(a.legs[0].sched_dep_utc) - absMin(b.legs[0].sched_dep_utc));
  return { status, tally, knock, chains };
}

// "3 hops on N123: F1 → F2 → …" (6 names, then "…"; a repeated flight number gets its date and origin).
export function chainLabel(ch) {
  const all = [ch.source, ...ch.legs];
  const count = new Map();
  for (const l of all) count.set(`${l.carrier}${l.flight}`, (count.get(`${l.carrier}${l.flight}`) ?? 0) + 1);
  const name = (l) => (count.get(`${l.carrier}${l.flight}`) > 1 ? `${l.carrier}${l.flight} (${+l.sched_dep_utc.slice(8, 10)} Sep, ${l.origin})` : `${l.carrier}${l.flight}`);
  const names = all.slice(0, 6).map(name).join(' → ') + (all.length > 6 ? ' → …' : '');
  return `${ch.legs.length} hop${ch.legs.length === 1 ? '' : 's'} on ${ch.tail}: ${names}`;
}

// ---- blast radius (queries/blast_radius.cypher; the CLI's tailchain/blast.py) ----
// The one row of blast_radius.cypher in the CLI's order: airports by (km, iata), cancelled by scheduled departure (ties
// in statement order), each downstream list by (hops, departure, leg id); plus the tallies the page shows.
export function blastModel(row) {
  const airports = [...(row?.airports ?? [])].sort((a, b) => a.km - b.km || (a.iata < b.iata ? -1 : 1));
  const cancelled = (row?.cancelled ?? []).map((c, i) => ({ ...c, i,
    downstream: [...c.downstream].sort((a, b) => a.hops - b.hops || absMin(a.sched_dep_utc) - absMin(b.sched_dep_utc) || (a.leg_id < b.leg_id ? -1 : 1)) }))
    .sort((a, b) => absMin(a.sched_dep_utc) - absMin(b.sched_dep_utc) || a.i - b.i);
  const byHops = [0, 0, 0, 0];
  const byAirport = new Map();
  let downstream = 0;
  for (const c of cancelled) {
    downstream += c.downstream.length;
    for (const d of c.downstream) byHops[d.hops - 1] += 1;
    const a = byAirport.get(c.origin) ?? { iata: c.origin, n: 0, codes: {} };
    a.n += 1;
    a.codes[c.cancel_code ?? '?'] = (a.codes[c.cancel_code ?? '?'] ?? 0) + 1;
    byAirport.set(c.origin, a);
  }
  const busiest = [...byAirport.values()].sort((a, b) => b.n - a.n || (a.iata < b.iata ? -1 : 1));
  return { airports, cancelled, downstream, byHops, byAirport, busiest };
}

// The CLI's first line: "PHL within 300 km: 20 airports; 85 departures cancelled 2026-09-21T14:00:00→2026-09-21T18:00:00".
export function blastHeadline(m, iata, km, from, to) {
  const n = m.airports.length, k = m.cancelled.length;
  return `${iata} within ${km} km: ${n} airport${n === 1 ? '' : 's'}; ${k} departure${k === 1 ? '' : 's'} cancelled ${from}→${to}`;
}

// A cancellation code's cause tone (spec 09 §1: colour means whose delay it was): A is the airline's own; B, C, D are
// weather, air traffic and security, not the airline.
export const codeTone = (code) => (code === 'A' ? 'airline' : code === 'B' || code === 'C' || code === 'D' ? 'outside' : 'unknown');
export const CODE_WORD = { A: 'the airline', B: 'weather', C: 'air traffic', D: 'security' };

// The great-circle distance in km (the haversine; Relate's point.distance on WGS-84 points agrees to well under 1 km
// at these ranges), and a ring of `n` points `km` from a centre, for drawing the radius on a projected map.
const R_EARTH = 6371.0088;
export function kmBetween(a, b) {
  const p1 = a.lat * RAD, p2 = b.lat * RAD, dl = (b.lon - a.lon) * RAD, dp = p2 - p1;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * R_EARTH * Math.asin(Math.sqrt(h));
}
export function ringPoints(c, km, n = 96) {
  const d = km / R_EARTH, p1 = c.lat * RAD, l1 = c.lon * RAD;
  return Array.from({ length: n }, (_, i) => {
    const b = (2 * Math.PI * i) / n;
    const p2 = Math.asin(Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(b));
    const l2 = l1 + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(p2));
    return { lat: p2 / RAD, lon: l2 / RAD };
  });
}

// A projector fitted to a ring of `km` around `c` (with room around it), for the blast radius's close-up.
export function ringProjector(c, km, W, H, pad = 1.18) {
  const pts = ringPoints(c, km * pad, 48);
  const lats = pts.map((p) => p.lat), lons = pts.map((p) => p.lon);
  return makeProjector(Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons), W, H, 8);
}

// An SVG path through projected points (closed with Z when `close`).
export function pathOf(points, proj, close = true) {
  return points.map((p, i) => { const q = proj(p.lat, p.lon); return `${i ? 'L' : 'M'}${q.x.toFixed(1)} ${q.y.toFixed(1)}`; }).join('') + (close ? 'Z' : '');
}

// A gentle arc between two projected points (a quadratic curve bowed to the left of travel by `bend` of its length).
export function arcPath(a, b, bend = 0.16) {
  const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, dx = b.x - a.x, dy = b.y - a.y;
  return `M${a.x.toFixed(1)} ${a.y.toFixed(1)}Q${(mx - dy * bend).toFixed(1)} ${(my + dx * bend).toFixed(1)} ${b.x.toFixed(1)} ${b.y.toFixed(1)}`;
}

// Greedy labels: each item {x, y, text, r} in priority order tries right, left, above and below its dot (then a short
// leader line down-right); a label that would overlap one already placed, or leave the frame, is skipped.
// Returns [{...item, lx, ly, anchor, leader}] for the placed ones. Width is estimated at `cw` px per character.
export function placeLabels(items, W, H, opts = {}) {
  const cw = opts.cw ?? 7, lh = opts.lh ?? 12, max = opts.max ?? Infinity;
  const pad = opts.pad ?? 2;
  // every dot is kept clear too, so a label never sits on another airport
  const boxes = [...(opts.avoid ?? []), ...items.map((it) => { const r = it.r ?? 3; return { x0: it.x - r, y0: it.y - r, x1: it.x + r, y1: it.y + r }; })];
  const hit = (b) => b.x0 < 2 || b.y0 < 2 || b.x1 > W - 2 || b.y1 > H - 2
    || boxes.some((o) => b.x0 < o.x1 + pad && b.x1 > o.x0 - pad && b.y0 < o.y1 + pad && b.y1 > o.y0 - pad);
  const out = [];
  for (const it of items) {
    if (out.length >= max) break;
    const w = it.text.length * cw, r = (it.r ?? 3) + 3;
    const tries = [
      { lx: it.x + r, ly: it.y + lh / 2 - 2, anchor: 'start', b: { x0: it.x + r, y0: it.y - lh / 2, x1: it.x + r + w, y1: it.y + lh / 2 } },
      { lx: it.x - r, ly: it.y + lh / 2 - 2, anchor: 'end', b: { x0: it.x - r - w, y0: it.y - lh / 2, x1: it.x - r, y1: it.y + lh / 2 } },
      { lx: it.x, ly: it.y - r, anchor: 'middle', b: { x0: it.x - w / 2, y0: it.y - r - lh, x1: it.x + w / 2, y1: it.y - r } },
      { lx: it.x, ly: it.y + r + lh - 2, anchor: 'middle', b: { x0: it.x - w / 2, y0: it.y + r, x1: it.x + w / 2, y1: it.y + r + lh } },
      { lx: it.x + 18, ly: it.y + 22, anchor: 'start', leader: true, b: { x0: it.x + 18, y0: it.y + 22 - lh + 2, x1: it.x + 18 + w, y1: it.y + 24 } },
    ];
    const ok = tries.find((t) => !hit(t.b));
    if (!ok) continue;
    boxes.push(ok.b);
    out.push({ ...it, lx: ok.lx, ly: ok.ly, anchor: ok.anchor, leader: Boolean(ok.leader) });
  }
  return out;
}
