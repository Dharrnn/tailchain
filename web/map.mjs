// The two map tools in "Under the hood" (spec 09 §6.6): the blast radius (queries/blast_radius.cypher, the CLI's
// `blast`) and the event replay (web/queries/replay.cypher with lib/model.mjs's point-in-time rule). Both are drawn
// as plain SVG on a hand-written Albers projection over a hand-traced outline (lib/usmap.mjs): no tiles, no CDN.
// Mounted by app.js; they read the live store only.
import { US_MAP, NE_INSET, continentalRows, groupByTail, replayState, chainLabel, hhmm, absMin,
  blastModel, blastHeadline, codeTone, CODE_WORD, ringPoints, ringProjector, pathOf, arcPath, placeLabels } from './lib/model.mjs';
import { CONUS, LAKES } from './lib/usmap.mjs';

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const pts = (arr) => arr.map(([lat, lon]) => ({ lat, lon }));
const fmt = (n) => n.toLocaleString('en-US');
const NE_LABELS = ['PHL', 'EWR', 'JFK', 'BOS', 'BWI', 'PIT', 'DCA', 'LGA', 'ISP', 'BDL', 'PVD', 'ALB', 'ABE', 'MDT', 'BUF', 'HPN'];

let ctx = null;          // { q, store, words, openLeg }
let AP = null;           // airports: Map iata -> row
let airportsP = null;
const S = { blast: { timer: 0, seq: 0, last: null }, replay: { date: '2026-09-21', min: 840, rows: new Map(), play: 0, seq: 0 } };

export function mountMaps(c) {
  ctx = c;
  $('#hood-blast').innerHTML = blastShell();
  $('#hood-replay').innerHTML = replayShell();
  wireBlast();
  wireReplay();
  document.addEventListener('tc-ready', wake);
  window.addEventListener('hashchange', wake);
  wake();
}

const visible = () => !$('#hood').hidden;
function wake() {
  const st = ctx.store();
  if (!st.core || !visible()) return;
  airportsP ??= ctx.q('airports', {}).then(({ rows }) => {
    AP = new Map(rows.filter((r) => r.lat != null).map((r) => [r.iata, r]));
    fillAirportSelect();
    drawBlastBase();
    drawReplayBase();
  });
  airportsP.then(() => {
    const dates = st.meta?.dates ?? [];
    for (const id of ['#bl-date', '#rp-date']) {
      const sel = $(id);
      if (dates.length && sel.options.length !== dates.length) {
        const cur = sel.value;
        sel.innerHTML = dates.map((d) => `<option value="${d}">${+d.slice(8)} Sep ${d.slice(0, 4)}</option>`).join('');
        sel.value = dates.includes(cur) ? cur : '2026-09-21';
      }
    }
    if (st.full) {
      $('#bl-form').querySelectorAll('select, input').forEach((el) => { el.disabled = false; });
      if (!S.blast.last) runBlast();
    } else $('#bl-status').textContent = 'The blast radius reads every day and every cancellation: it runs once the whole graph has loaded in this tab (the line at the top says how far it has got).';
    $('#rp-form').querySelectorAll('select, input, button').forEach((el) => { el.disabled = false; });
    if (!S.replay.rows.has(S.replay.date)) loadReplay();
  });
}

// ---- shared drawing -------------------------------------------------------------------------------------------------
const clipId = (k) => `land-${k}`;
function landLayer(proj, k) {
  const land = pathOf(pts(CONUS), proj);
  return `<defs><clipPath id="${clipId(k)}"><path d="${land}"/></clipPath></defs>
    <path class="mp-land" d="${land}"/>
    <g clip-path="url(#${clipId(k)})">${LAKES.map((l) => `<path class="mp-lake" d="${pathOf(pts(l), proj)}"/>`).join('')}</g>`;
}
function graticule(proj) {
  const lines = [];
  for (const lat of [30, 40, 50]) lines.push(pathOf(Array.from({ length: 61 }, (_, i) => ({ lat, lon: -130 + i })), proj, false));
  for (const lon of [-120, -100, -80]) lines.push(pathOf(Array.from({ length: 31 }, (_, i) => ({ lat: 22 + i, lon })), proj, false));
  return `<path class="mp-grat" d="${lines.join('')}"/>`;
}
function scaleBar(proj, x, y, km = 500) {
  // pixels per km at the map's middle latitude, measured along a parallel
  const b = proj.bounds, lat = (b.lat0 + b.lat1) / 2, lon = (b.lon0 + b.lon1) / 2;
  const a = proj(lat, lon), dlon = km / (111.32 * Math.cos((lat * Math.PI) / 180));
  const c = proj(lat, lon + dlon);
  const w = Math.hypot(c.x - a.x, c.y - a.y);
  return `<g class="mp-scale" transform="translate(${x} ${y})"><path d="M0 -4V0H${w.toFixed(1)}V-4"/><text x="${(w / 2).toFixed(1)}" y="-7" text-anchor="middle">${km} km</text></g>`;
}
const labelSvg = (ls, cls = 'mp-lbl') => ls.map((l) => `${l.leader ? `<path class="mp-leader" d="M${l.x.toFixed(1)} ${l.y.toFixed(1)}L${(l.lx - 2).toFixed(1)} ${(l.ly - 4).toFixed(1)}"/>` : ''}<text class="${cls}" x="${l.lx.toFixed(1)}" y="${l.ly.toFixed(1)}" text-anchor="${l.anchor}">${esc(l.text)}</text>`).join('');

// ---- blast radius ---------------------------------------------------------------------------------------------------
function blastShell() {
  return `<h2>Blast radius</h2>
  <p class="lede">Pick an airport and a radius. The page counts cancelled departures inside it, then the legs those aircraft reach 1 to 4 hops later: <code>point.distance</code> on each airport’s location, then <code>NEXT_ON_TAIL*1..4</code> forward, in one statement (<code>queries/blast_radius.cypher</code>, the CLI’s <code>blast</code>).</p>
  <form class="mp-ctl" id="bl-form" onsubmit="return false">
    <label class="mp-f mp-wide"><span>Airport</span><select id="bl-ap" disabled><option value="PHL">PHL: Philadelphia International Airport</option></select></label>
    <label class="mp-f mp-range"><span>Radius <output id="bl-km-o" for="bl-km">300 km</output></span><input id="bl-km" type="range" min="50" max="600" step="25" value="300" disabled></label>
    <label class="mp-f"><span>Date</span><select id="bl-date" disabled><option value="2026-09-21">21 Sep 2026</option></select></label>
    <label class="mp-f"><span>From (UTC)</span><input id="bl-from" type="time" value="14:00" disabled></label>
    <label class="mp-f"><span>To (UTC)</span><input id="bl-to" type="time" value="18:00" disabled></label>
  </form>
  <p class="mp-status" id="bl-status" role="status" aria-live="polite">Waits for the live store.</p>
  <div class="mp-grid">
    <figure class="mp-map" id="bl-map" aria-labelledby="bl-map-t"><figcaption class="vh" id="bl-map-t">Radius around the chosen airport, its cancelled departures and the flights their aircraft reach</figcaption><div class="mp-svg" id="bl-svg"></div></figure>
    <aside class="mp-side" id="bl-side" aria-live="polite">
      <figure class="mp-inset"><div id="bl-inset"></div><figcaption id="bl-inset-cap">Inside the radius</figcaption></figure>
      <div class="mp-stats" id="bl-stats"></div>
    </aside>
  </div>
  <p class="mp-cap" id="bl-cap"></p>
  <div class="mp-legend" id="bl-legend">
    <span><i class="mk outside"></i>Cancelled: air traffic, weather or security (not the airline)</span>
    <span><i class="mk airline"></i>Cancelled: the airline’s own (code A)</span>
    <span><i class="ln"></i>A flight the cancelled plane was due to fly next, fainter with each hop</span>
    <span><i class="rg"></i>The radius</span>
  </div>`;
}

function wireBlast() {
  const rerun = () => { clearTimeout(S.blast.timer); S.blast.timer = setTimeout(runBlast, 180); };
  $('#bl-km').addEventListener('input', () => { $('#bl-km-o').textContent = `${$('#bl-km').value} km`; rerun(); });
  for (const id of ['#bl-ap', '#bl-date', '#bl-from', '#bl-to']) $(id).addEventListener('change', rerun);
}

function fillAirportSelect() {
  const sel = $('#bl-ap');
  const cur = sel.value || 'PHL';
  sel.innerHTML = [...AP.values()].map((a) => `<option value="${a.iata}">${esc(a.iata)}: ${esc(a.name)}</option>`).join('');
  sel.value = AP.has(cur) ? cur : 'PHL';
}

function blastParams() {
  const a = AP.get($('#bl-ap').value);
  const date = $('#bl-date').value;
  const from = `${date}T${$('#bl-from').value || '00:00'}:00`;
  const to = `${date}T${$('#bl-to').value || '23:59'}:00`;
  return { a, km: +$('#bl-km').value, from, to, params: { lat: a.lat, lon: a.lon, radius_km: +$('#bl-km').value, from, to } };
}

async function runBlast() {
  if (!AP || !ctx.store().full) return;
  const my = ++S.blast.seq;
  const p = blastParams();
  if (p.to <= p.from) { $('#bl-status').textContent = 'The window is empty: "To" must be after "From".'; return; }
  $('#bl-status').textContent = `Running blast_radius.cypher for ${p.a.iata}, ${p.km} km…`;
  $('#bl-map').classList.add('busy');
  try {
    const t = performance.now();
    const r = await ctx.q('blast_radius', p.params);
    if (my !== S.blast.seq) return;
    const m = blastModel(r.rows[0]);
    S.blast.last = { p, m };
    drawBlast(p, m);
    $('#bl-status').textContent = `Live: blast_radius.cypher ${r.ms != null ? `${r.ms.toFixed(1)} ms in the engine` : ''} (${Math.round(performance.now() - t)} ms with the round trip) in Relate 1.6.0 WASM, this tab.`;
  } catch (err) {
    if (my === S.blast.seq) $('#bl-status').textContent = `The blast radius query did not finish: ${err.message}`;
  } finally {
    if (my === S.blast.seq) $('#bl-map').classList.remove('busy');
  }
}

function drawBlastBase() {
  const P = US_MAP;
  const dots = [...AP.values()].map((a) => { const q = P(a.lat, a.lon); return `<circle class="mp-ap" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="1.5"/>`; }).join('');
  $('#bl-svg').innerHTML = `<svg viewBox="0 0 ${P.W} ${P.H}" role="img" aria-label="Map of the contiguous United States with every airport in the data">${landLayer(P, 'bl')}${graticule(P)}<g>${dots}</g>${scaleBar(P, 24, 520)}</svg>`;
}

function drawBlast(p, m) {
  const P = US_MAP;
  const centre = { lat: p.a.lat, lon: p.a.lon };
  const inRange = new Set(m.airports.map((a) => a.iata));
  const ring = pathOf(ringPoints(centre, p.km), P);
  const op = [0.62, 0.42, 0.28, 0.18];
  const arcs = [];
  const destCount = new Map();
  for (const c of m.cancelled) {
    for (const d of c.downstream) {
      const o = AP.get(d.origin), e = AP.get(d.dest);
      if (!o || !e) continue;
      arcs.push({ h: d.hops, d: arcPath(P(o.lat, o.lon), P(e.lat, e.lon)) });
      if (!inRange.has(d.dest)) destCount.set(d.dest, (destCount.get(d.dest) ?? 0) + 1);
    }
  }
  arcs.sort((a, b) => b.h - a.h);   // the first hop on top
  const rOf = (n) => Math.min(15, 3 + Math.sqrt(n) * 1.6);
  const bubble = (P2, a, scale = 1) => {
    const x = m.byAirport.get(a.iata);
    const q = P2(a.lat, a.lon);
    const codes = Object.entries(x.codes).sort((u, v) => v[1] - u[1]);
    const tone = codeTone(codes[0][0]);
    const words = codes.map(([k, n]) => `${n} ${CODE_WORD[k] ?? `code ${k}`}`).join(', ');
    return `<circle class="mp-cx ${tone}" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${(rOf(x.n) * scale).toFixed(1)}"><title>${esc(`${a.iata}: ${x.n} cancelled (${words})`)}</title></circle>`;
  };
  const busy = m.busiest.map((b) => AP.get(b.iata)).filter(Boolean);
  const all = [...AP.values()].map((a) => { const q = P(a.lat, a.lon); return `<circle class="mp-ap${inRange.has(a.iata) ? ' in' : ''}" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${inRange.has(a.iata) ? 2 : 1.4}"><title>${esc(a.iata)}: ${esc(a.name)}</title></circle>`; }).join('');
  const dests = [...destCount.entries()].sort((a, b) => b[1] - a[1]);
  const destDots = dests.map(([iata, n]) => { const a = AP.get(iata); const q = P(a.lat, a.lon); return `<circle class="mp-dest" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="2.6"><title>${esc(`${iata}: ${n} downstream flight${n === 1 ? '' : 's'} from the cancelled planes`)}</title></circle>`; }).join('');
  const c0 = P(centre.lat, centre.lon);
  const labels = placeLabels([
    { x: c0.x, y: c0.y, text: p.a.iata, r: 6 },
    ...dests.slice(0, 9).map(([iata]) => { const a = AP.get(iata); const q = P(a.lat, a.lon); return { x: q.x, y: q.y, text: iata, r: 3 }; }),
  ], P.W, P.H);
  $('#bl-svg').innerHTML = `<svg viewBox="0 0 ${P.W} ${P.H}" role="img" aria-labelledby="bl-t bl-d"><title id="bl-t">${esc(`Radius of ${p.km} km around ${p.a.iata}`)}</title>
    <desc id="bl-d">${esc(`${m.airports.length} airports in range, ${m.cancelled.length} cancelled departures between ${hhmm(p.from)} and ${hhmm(p.to)} UTC, and ${m.downstream} flights their aircraft were due to fly 1 to 4 hops later, drawn as arcs from origin to destination.`)}</desc>
    ${landLayer(P, 'bl')}${graticule(P)}
    <path class="mp-ring" d="${ring}"/>
    <g>${all}</g>
    <g class="mp-arcs">${arcs.map((a) => `<path class="mp-arc" d="${a.d}" style="opacity:${op[a.h - 1]}"/>`).join('')}</g>
    <g>${destDots}</g>
    <g>${busy.map((a) => bubble(P, a, 0.8)).join('')}</g>
    ${labelSvg(labels)}
    ${scaleBar(P, 24, 520)}
  </svg>`;
  // the close-up
  const IW = 380, IH = 300;
  const Q = ringProjector(centre, p.km, IW, IH);
  const near = [...AP.values()].filter((a) => { const q = Q(a.lat, a.lon); return q.x > -10 && q.y > -10 && q.x < IW + 10 && q.y < IH + 10; });
  const cq = Q(centre.lat, centre.lon);
  const inLabels = placeLabels([
    { x: cq.x, y: cq.y, text: `${p.a.iata}${m.byAirport.get(p.a.iata) ? ` ${m.byAirport.get(p.a.iata).n}` : ''}`, r: 7 },
    ...m.busiest.filter((b) => b.iata !== p.a.iata).map((b) => { const a = AP.get(b.iata); const q = Q(a.lat, a.lon); return { x: q.x, y: q.y, text: `${b.iata} ${b.n}`, r: rOf(b.n) * 1.2 }; }),
    ...m.airports.filter((a) => !m.byAirport.has(a.iata) && a.iata !== p.a.iata).map((a0) => { const a = AP.get(a0.iata); const q = Q(a.lat, a.lon); return { x: q.x, y: q.y, text: a0.iata, r: 2, quiet: true }; }),
  ], IW, IH, { max: 14, cw: 7, avoid: m.busiest.map((b) => { const a = AP.get(b.iata); const q = Q(a.lat, a.lon); const r = rOf(b.n) * 1.2; return { x0: q.x - r, y0: q.y - r, x1: q.x + r, y1: q.y + r }; }) });
  $('#bl-inset').innerHTML = `<svg viewBox="0 0 ${IW} ${IH}" role="img" aria-label="${esc(`Close-up: the ${m.airports.length} airports within ${p.km} km of ${p.a.iata} and their cancelled departures`)}">
    <rect class="mp-sea" width="${IW}" height="${IH}"/>${landLayer(Q, 'bli')}
    <path class="mp-ring" d="${pathOf(ringPoints(centre, p.km), Q)}"/>
    ${near.map((a) => { const q = Q(a.lat, a.lon); return `<circle class="mp-ap${inRange.has(a.iata) ? ' in' : ''}" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${inRange.has(a.iata) ? 2.4 : 1.6}"><title>${esc(a.iata)}: ${esc(a.name)}</title></circle>`; }).join('')}
    ${busy.map((a) => bubble(Q, a, 1.2)).join('')}
    <circle class="mp-centre" cx="${cq.x.toFixed(1)}" cy="${cq.y.toFixed(1)}" r="3"/>
    ${inLabels.map((l) => `${l.leader ? `<path class="mp-leader" d="M${l.x.toFixed(1)} ${l.y.toFixed(1)}L${(l.lx - 2).toFixed(1)} ${(l.ly - 4).toFixed(1)}"/>` : ''}<text class="mp-lbl${l.quiet ? ' quiet' : ''}" x="${l.lx.toFixed(1)}" y="${l.ly.toFixed(1)}" text-anchor="${l.anchor}">${esc(l.text)}</text>`).join('')}
    ${scaleBar(Q, 14, IH - 12, p.km >= 300 ? 100 : 50)}
  </svg>`;
  $('#bl-inset-cap').textContent = `Inside the radius: ${m.airports.length} airport${m.airports.length === 1 ? '' : 's'} within ${p.km} km of ${p.a.iata}; a number is that airport’s cancelled departures.`;
  const hopRows = m.byHops.map((n, i) => `<tr><th scope="row">${i + 1} hop${i ? 's' : ''}</th><td>${fmt(n)}</td><td><span class="mp-bar" style="width:${m.downstream ? Math.round((100 * n) / Math.max(...m.byHops)) : 0}%"></span></td></tr>`).join('');
  const list = m.cancelled.slice(0, 50).map((c) => `<li><span class="mono">${esc(hhmm(c.sched_dep_utc))}</span> ${esc(c.leg_id.split(':').slice(1, 3).join(''))} from ${esc(c.origin)}, code ${esc(c.cancel_code ?? '?')}, ${c.downstream.length} downstream</li>`).join('');
  const cmd = `./tailchain.sh blast --airport ${p.a.iata} --from ${p.from} --to ${p.to}${p.km !== 300 ? ` --radius ${p.km}` : ''}`;
  $('#bl-stats').innerHTML = `<div class="mp-big"><b>${fmt(m.cancelled.length)}</b><span>cancelled departures within ${p.km} km of ${esc(p.a.iata)}, ${esc(hhmm(p.from))}-${esc(hhmm(p.to))} UTC</span></div>
    <div class="mp-big"><b>${fmt(m.downstream)}</b><span>downstream legs reached in 1 to 4 hops</span></div>
    <table class="mp-hops"><caption>Legs reached downstream, by hops from a cancelled departure</caption><tbody>${hopRows}</tbody></table>
    <p class="mp-cli"><span>Same as the CLI:</span> ${esc(blastHeadline(m, p.a.iata, p.km, p.from, p.to))}</p>
    <p class="mp-cmd"><code>${esc(cmd)}</code></p>
    ${m.cancelled.length ? `<details class="mp-det"><summary>Cancelled departures in range (${fmt(m.cancelled.length)})</summary><ul>${list}</ul>${m.cancelled.length > 50 ? `<p class="mp-more">${m.cancelled.length - 50} more not shown.</p>` : ''}</details>` : ''}`;
  $('#bl-cap').textContent = `${m.airports.length} airport${m.airports.length === 1 ? '' : 's'} in range. Labelled: ${p.a.iata} and the airports the cancelled planes were due to reach most often; hover a dot for any airport. ${m.busiest.length ? `Cancelled departures by airport: ${m.busiest.map((b) => `${b.iata} ${b.n}`).join(', ')}.` : 'No cancelled departures in this window.'}`;
}

// ---- event replay ---------------------------------------------------------------------------------------------------
function replayShell() {
  return `<h2>Event replay</h2>
  <p class="lede">The story is the knock-on: a flight whose aircraft came from a cancelled or 60-minute-late leg. Only those are drawn in colour. Press Play, or drag the time, to watch the knock-on grow through the day.</p>
  <form class="mp-ctl" id="rp-form" onsubmit="return false">
    <label class="mp-f"><span>Date</span><select id="rp-date" disabled><option value="2026-09-21">21 Sep 2026</option></select></label>
    <label class="mp-f mp-time"><span>Time of day (UTC) <output id="rp-t-o" for="rp-t">14:00</output></span><input id="rp-t" type="range" min="0" max="1425" step="15" value="840" disabled></label>
    <button class="btn" type="button" id="rp-play" disabled aria-pressed="false">Play</button>
    <label class="mp-chk"><input type="checkbox" id="rp-all" disabled> Show all flights (faint)</label>
  </form>
  <p class="mp-status" id="rp-status" role="status" aria-live="polite">Live replay loads with Relate WASM.</p>
  <div class="mp-grid">
    <figure class="mp-map" id="rp-map"><div class="mp-svg" id="rp-svg"></div><p class="mp-clock" id="rp-clock" aria-hidden="true"></p></figure>
    <aside class="mp-side" aria-live="polite">
      <figure class="mp-inset"><div id="rp-inset"></div><figcaption>The Northeast corridor</figcaption></figure>
      <div class="mp-stats" id="rp-stats"></div>
    </aside>
  </div>
  <div class="mp-legend">
    <span><i class="ln cx"></i>Knock-on from a cancelled leg</span>
    <span><i class="ln late"></i>Knock-on from a late leg (60+ min)</span>
    <span><i class="ln src"></i>The leg it came from</span>
  </div>`;
}

function wireReplay() {
  const t = $('#rp-t');
  t.addEventListener('input', () => { S.replay.min = +t.value; drawReplay(); });
  $('#rp-date').addEventListener('change', () => { S.replay.date = $('#rp-date').value; stop(); loadReplay(); });
  $('#rp-all').addEventListener('change', () => { drawReplayBase(); drawReplay(); });
  $('#rp-play').addEventListener('click', () => (S.replay.play ? stop() : play()));
  $('#rp-stats').addEventListener('click', (e) => {
    const b = e.target.closest('[data-open]');
    if (!b) return;
    e.preventDefault();
    e.stopPropagation();
    ctx.openLeg(b.dataset.open);
  });
}
function play() {
  if (+$('#rp-t').value >= 1425) { $('#rp-t').value = 0; S.replay.min = 0; }
  $('#rp-play').textContent = 'Pause';
  $('#rp-play').setAttribute('aria-pressed', 'true');
  S.replay.play = setInterval(() => {
    const v = Math.min(1425, +$('#rp-t').value + 15);
    $('#rp-t').value = v;
    S.replay.min = v;
    drawReplay();
    if (v >= 1425) stop();
  }, 700);
}
function stop() {
  clearInterval(S.replay.play);
  S.replay.play = 0;
  $('#rp-play').textContent = 'Play';
  $('#rp-play').setAttribute('aria-pressed', 'false');
}

async function loadReplay() {
  const date = S.replay.date;
  if (S.replay.rows.has(date)) { drawReplayBase(); drawReplay(); return; }
  const my = ++S.replay.seq;
  $('#rp-status').textContent = `Reading every leg of ${+date.slice(8)} Sep from the live store (replay.cypher)…`;
  try {
    await airportsP;
    const r = await ctx.q('replay', { date });
    const rows = continentalRows(r.rows, AP);
    const byTail = groupByTail(rows);
    S.replay.rows.set(date, { rows, byTail, ms: r.ms, total: r.rows.length });
    if (my !== S.replay.seq || date !== S.replay.date) return;
    $('#rp-status').textContent = `Live: replay.cypher ${r.ms != null ? `${r.ms.toFixed(0)} ms` : ''} in Relate 1.6.0 WASM, this tab: ${fmt(r.rows.length)} legs on ${+date.slice(8)} Sep, ${fmt(rows.length)} inside the continental map. The knock-on is recomputed in the page at each time.`;
    drawReplayBase();
    drawReplay();
  } catch (err) {
    if (my === S.replay.seq) $('#rp-status').textContent = `The replay query did not finish: ${err.message}`;
  }
}

function drawReplayBase() {
  if (!AP) return;
  const P = US_MAP;
  const day = S.replay.rows.get(S.replay.date);
  const showAll = $('#rp-all').checked && day;
  const faint = showAll ? day.rows.map((r) => { const o = AP.get(r.origin), d = AP.get(r.dest); const a = P(o.lat, o.lon), b = P(d.lat, d.lon); return `M${a.x.toFixed(0)} ${a.y.toFixed(0)}L${b.x.toFixed(0)} ${b.y.toFixed(0)}`; }).join('') : '';
  const dots = [...AP.values()].map((a) => { const q = P(a.lat, a.lon); return q.x < 0 || q.y < 0 || q.x > P.W || q.y > P.H ? '' : `<circle class="mp-ap" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="1.5"><title>${esc(a.iata)}: ${esc(a.name)}</title></circle>`; }).join('');
  $('#rp-svg').innerHTML = `<svg viewBox="0 0 ${P.W} ${P.H}" role="img" aria-labelledby="rp-t-t rp-t-d"><title id="rp-t-t">Continental US: knock-on flights at the chosen time</title><desc id="rp-t-d">Waiting for the day's legs.</desc>
    ${landLayer(P, 'rp')}${graticule(P)}${faint ? `<path class="mp-faint" d="${faint}"/>` : ''}<g>${dots}</g><g id="rp-live"></g>${scaleBar(P, 24, 520)}</svg>`;
  const I = NE_INSET;
  const neDots = [...AP.values()].map((a) => { const q = I(a.lat, a.lon); return q.x < 0 || q.y < 0 || q.x > I.W || q.y > I.H ? '' : `<circle class="mp-ap" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="1.8"><title>${esc(a.iata)}</title></circle>`; }).join('');
  const neLabels = placeLabels(NE_LABELS.map((c) => AP.get(c)).filter(Boolean).map((a) => { const q = I(a.lat, a.lon); return { x: q.x, y: q.y, text: a.iata, r: 2 }; }), I.W, I.H, { cw: 7.2 });
  $('#rp-inset').innerHTML = `<svg viewBox="0 0 ${I.W} ${I.H}" role="img" aria-label="The Northeast corridor: the same knock-on legs, closer"><rect class="mp-sea" width="${I.W}" height="${I.H}"/>${landLayer(I, 'rpi')}${neDots}<g id="rp-ne"></g>${labelSvg(neLabels, 'mp-lbl quiet')}</svg>`;
}

function drawReplay() {
  $('#rp-t-o').textContent = `${String(Math.floor(S.replay.min / 60)).padStart(2, '0')}:${String(S.replay.min % 60).padStart(2, '0')}`;
  const day = S.replay.rows.get(S.replay.date);
  if (!day || !AP) return;
  const t = absMin(`${S.replay.date}T00:00:00`) + S.replay.min;
  const st = replayState(day.rows, day.byTail, t);
  const byId = new Map(day.rows.map((r) => [r.leg_id, r]));
  const knock = [...st.knock.entries()].map(([id, src]) => ({ leg: byId.get(id), src, cx: st.status.get(src.leg_id) === 'cancelled' }));
  const sources = new Map(knock.map((k) => [k.src.leg_id, k.src]));
  const line = (P, r) => { const o = AP.get(r.origin), d = AP.get(r.dest); return arcPath(P(o.lat, o.lon), P(d.lat, d.lon), 0.12); };
  const ripples = new Map();
  for (const r of day.rows) {
    if (!r.cancelled) continue;
    const s = absMin(r.sched_dep_utc);
    if (s <= t && s > t - 60) ripples.set(r.origin, (ripples.get(r.origin) ?? 0) + 1);
  }
  const layer = (P, scale = 1) => {
    const srcs = [...sources.values()].map((r) => `<path class="mp-src" d="${line(P, r)}"/>`).join('');
    const ks = knock.map((k) => `<path class="mp-knock ${k.cx ? 'cx' : 'late'}" d="${line(P, k.leg)}"><title>${esc(`${k.leg.carrier}${k.leg.flight} ${k.leg.origin} to ${k.leg.dest}: ${st.status.get(k.leg.leg_id) === 'cancelled' ? 'cancelled' : `+${k.leg.dep_delay} min at departure`}; from ${k.src.carrier}${k.src.flight}, ${k.cx ? 'cancelled' : `${k.src.dep_delay} min late`}`)}</title></path>`).join('');
    const rp = [...ripples.entries()].map(([iata, n]) => { const a = AP.get(iata); const q = P(a.lat, a.lon); return `<circle class="mp-ripple" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${((4 + Math.sqrt(n) * 2.2) * scale).toFixed(1)}"><title>${esc(`${iata}: ${n} cancelled in the last hour`)}</title></circle>`; }).join('');
    return `${rp}${srcs}${ks}`;
  };
  const P = US_MAP;
  const airports = new Map();
  for (const k of knock) for (const c of [k.leg.origin, k.leg.dest]) airports.set(c, (airports.get(c) ?? 0) + 1);
  const ranked = [...airports.entries()].sort((a, b) => b[1] - a[1]).map(([c]) => AP.get(c)).filter(Boolean);
  const kdots = ranked.map((a) => { const q = P(a.lat, a.lon); return `<circle class="mp-kap" cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="2.6"/>`; }).join('');
  const labels = placeLabels(ranked.map((a) => { const q = P(a.lat, a.lon); return { x: q.x, y: q.y, text: a.iata, r: 3 }; }), P.W, P.H, { max: 24 });
  const live = $('#rp-live');
  if (live) live.innerHTML = `${layer(P)}${kdots}${labelSvg(labels)}`;
  const ne = $('#rp-ne');
  if (ne) ne.innerHTML = layer(NE_INSET, 1.2);
  const desc = $('#rp-svg desc');
  const clock = $('#rp-t-o').textContent;
  if (desc) desc.textContent = `At ${clock} UTC: ${knock.length} knock-on legs so far today, drawn in colour; ${sources.size} legs they came from drawn quietly.`;
  $('#rp-clock').innerHTML = `<b>${clock}</b> UTC · ${+S.replay.date.slice(8)} Sep`;
  const chains = st.chains.slice(0, 3);
  $('#rp-stats').innerHTML = `<div class="mp-big"><b>${fmt(st.knock.size)}</b><span>knock-on legs so far today</span></div>
    <p class="mp-quiet">${fmt(sources.size)} source legs drawn quietly</p>
    <p class="mp-sum">At ${clock} UTC: ${fmt(st.knock.size)} knock-on legs so far today, each flying an aircraft that came from a cancelled or 60+ min late leg. Now: ${fmt(st.tally.cancelled)} cancelled, ${fmt(st.tally.late60)} departed 60+ min late, ${fmt(st.tally.late15)} 15 to 59 min late.</p>
    <h3 class="mp-h3">Longest knock-on chains</h3>
    ${chains.length ? `<div class="mp-chains">${chains.map((ch) => `<button type="button" class="chip mp-chain" data-open="${esc(ch.legs[ch.legs.length - 1].leg_id)}" title="Open the last leg in “Why was it late?”">${esc(chainLabel(ch))}</button>`).join('')}</div><p class="mp-hint">Open the last leg in “Why was it late?”</p>` : '<p class="mp-quiet">No knock-on chains yet at this time.</p>'}
    <details class="mp-det"><summary>Knock-on legs at this time</summary>${knockTable(knock, st)}</details>`;
}

function knockTable(knock, st) {
  if (!knock.length) return '<p class="mp-quiet">None yet.</p>';
  const rows = [...knock].sort((a, b) => absMin(a.leg.sched_dep_utc) - absMin(b.leg.sched_dep_utc));
  const shown = rows.slice(0, 60);
  return `<div class="tablewrap"><table class="rt"><caption>(${shown.length} of ${rows.length} shown)</caption><thead><tr><th>Flight</th><th>Route</th><th>Sched dep</th><th>Status</th></tr></thead><tbody>${shown.map((k) => `<tr><td>${esc(k.leg.carrier + k.leg.flight)}</td><td>${esc(k.leg.origin)} to ${esc(k.leg.dest)}</td><td>${esc(hhmm(k.leg.sched_dep_utc))}</td><td>${st.status.get(k.leg.leg_id) === 'cancelled' ? 'Cancelled' : `+${k.leg.dep_delay} min at departure`}; from ${esc(k.src.carrier + k.src.flight)}</td></tr>`).join('')}</tbody></table></div>`;
}

