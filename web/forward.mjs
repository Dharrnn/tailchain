// "What happens next?" under an answer (spec 09 §3.5-§3.6): three cards (the plane's next flights, the connections it
// made impossible at the hub, watch a whole day) and the panel of the open one. The carry rule and the bank sums are in
// lib/next.mjs; the rows come from web/queries/forward.cypher and bank.cypher on the live store. Mounted by app.js,
// which passes its query function, its words and the min-turn table.
import { forwardChain, forwardNumber, bankSummary, bankNumber, bankLine, laterWords, seedOf, foldedScale } from './lib/next.mjs';
import { fl, dur, late, signed, toneOf, nameOf } from './lib/answer.mjs';

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const STAGGER = [0, 55, 100, 140, 175, 205, 230, 250];

let ctx = null;        // { q, words, table }
let shown = null;      // the answer on screen
const cache = new Map();   // leg id -> { seed, fc, bank, ms, error }: an answer is drawn again (precomputed, then live)
let view = 'fwd';      // the open card, or null

export function mountNext(c) {
  ctx = c;
  const host = $('#next');
  host.addEventListener('click', (e) => {
    const b = e.target.closest('.ncard');
    if (!b) return;
    document.body.classList.toggle('instant', e.detail === 0);
    view = view === b.dataset.v ? null : b.dataset.v;
    paint(false);
    if (view) $('#nx-panel').scrollIntoView({ block: 'nearest', behavior: e.detail === 0 ? 'auto' : 'smooth' });
  });
  // app.js announces each answer it draws; a state box (pending, not found) hides this section with the answer.
  document.addEventListener('tc-answer', (e) => showNext(e.detail));
  new MutationObserver(() => { if ($('#answer').classList.contains('pending')) host.hidden = true; })
    .observe($('#answer'), { attributes: true, attributeFilter: ['class'] });
  const now = c.current?.();
  if (now && !$('#answer').classList.contains('pending')) showNext(now);
}

// Each answer app.js draws (its `tc-answer` event).
export function showNext(c) {
  const host = $('#next');
  if (!host || !ctx) return;
  shown = c;
  if (c.d.decision === 'not_late') { host.hidden = true; return; }
  host.hidden = false;
  if (!cache.has(c.id)) load(c);
  paint(true);
}

async function load(c) {
  const W = ctx.words();
  const id = c.id;
  const seed = seedOf(c.res, c.d);
  const set = (x) => { cache.set(id, { ...cache.get(id), ...x }); if (shown?.id === id) paint(true); };
  cache.set(id, { seed });
  try {
    const fw = await ctx.q('forward', { id: seed.leg_id, max_hops: 6 });
    set({ fc: forwardChain(seed, fw.rows, ctx.table()), ms: { forward: fw.ms } });
    const bk = await ctx.q('bank', { ids: [seed.leg_id, ...fw.rows.map((r) => r.leg_id)] });
    set({ bank: bankSummary(bk.rows, W.city), ms: { ...cache.get(id).ms, bank: bk.ms } });
  } catch (err) {
    set({ error: err.message });
  }
}

function paint(quiet) {
  const c = shown, host = $('#next');
  if (!c || !host || c.d.decision === 'not_late') return;
  const n = cache.get(c.id) ?? {};
  const fwdNum = n.fc ? forwardNumber(n.fc) : n.error ? 'did not load' : 'reading forward.cypher…';
  const bankNum = n.bank ? bankNumber(n.bank) : n.error ? 'did not load' : 'reading bank.cypher…';
  const cards = [
    ['fwd', 'This plane’s next flights', fwdNum],
    ['bank', 'Connections it made impossible at the hub', bankNum],
    ['day', 'Watch a whole day', 'every US flight, 19-23 Sep'],
  ];
  host.innerHTML = `<div class="nx-head"><h2 id="next-h">What happens next?</h2>
      <p>The same aircraft, forward from where the delay started: the flights it could reach, and the hub connections those flights made impossible.</p></div>
    <div class="nx-cards" role="group" aria-label="What happens next">${cards.map(([v, t, num]) => `<button type="button" class="ncard" data-v="${v}" aria-pressed="${view === v}" aria-controls="nx-panel">
      <span class="nt">${esc(t)}</span><span class="nn${num.startsWith('reading') ? ' wait' : ''}">${esc(num)}</span></button>`).join('')}</div>
    <section class="dir nx-panel" id="nx-panel" aria-live="polite" ${view ? '' : 'hidden'}>${view ? panel(view, c, quiet) : ''}</section>`;
  host.querySelectorAll('.nx-panel .col').forEach((el, i) => { el.style.animationDelay = `${STAGGER[i] ?? 250}ms`; });
}

const src = (n) => (n.ms ? `Live: forward.cypher${n.ms.forward != null ? ` ${n.ms.forward.toFixed(1)} ms` : ''}${n.ms.bank != null ? `, bank.cypher ${n.ms.bank.toFixed(1)} ms` : ''} in Relate 1.6.0 WASM, this tab.` : '');

function panel(v, c, quiet) {
  if (v === 'day') return dayPanel();
  const n = cache.get(c.id) ?? {};
  if (n.error) return `<div class="dir-head"><h2>${v === 'fwd' ? 'Forward to what it reached' : 'Connections it made impossible at the hub'}</h2><p>The live query did not finish: ${esc(n.error)}</p></div>`;
  if (!n.fc || (v === 'bank' && !n.bank)) return `<div class="dir-head"><h2>${v === 'fwd' ? 'Forward to what it reached' : 'Connections it made impossible at the hub'}</h2><p class="nx-wait">Walking the aircraft forward along <code>NEXT_ON_TAIL</code> on the live store in this tab…</p></div>`;
  return v === 'fwd' ? fwdPanel(c, n, quiet) : bankPanel(c, n, quiet);
}

const colTemplate = (wide, narrow) => `repeat(${wide}, minmax(176px, 1.2fr))${narrow ? ` repeat(${narrow}, minmax(130px, 0.8fr))` : ''}`;

function fwdPanel(c, n, quiet) {
  const W = ctx.words();
  const { fc, seed } = n;
  const anchor = c.res.path[0];
  const tone = toneOf(c.d.decision);
  const isRoot = Boolean(c.d.root) && seed.leg_id === c.d.root.leg_id && c.d.root.hops_back > 0;
  const atIso = fc.at == null ? null : W.addMin(seed.sched_dep_utc, seed.dep_delay);
  const when = atIso ? `${W.clock(atIso, seed.origin)} (${W.zulu(atIso)})` : '';
  const banks = new Map((n.bank?.all ?? []).map((b) => [b.leg_id, b]));
  const yoursIn = (b) => b.exposed_flights.includes(`${fl(anchor)} to ${anchor.dest}`) && b.leg_id !== anchor.leg_id;
  const bankP = (id) => {
    const b = banks.get(id);
    return b && b.exposed > 0 ? `<p class="turn nx-bank">${esc(bankLine(b, W, { yours: yoursIn(b) }))}</p>` : '';
  };
  const sub = fc.nothing ? 'The plane’s later flights, each given the delay minus the slack in its turn.'
    : `Carried forward from ${fl(seed)}’s actual departure, ${signed(seed.dep_delay)} at ${W.zulu(atIso)}, through each scheduled turn: each later flight gets what reached the one before minus the slack in its turn, as if it flew to schedule. These are a forecast from ${W.clock(atIso, seed.origin)}, not what BTS recorded; the graph card above counts the minutes each turn actually passed on, from each flight’s recorded arrival, so its numbers differ.`;
  const seedText = fc.nothing
    ? (seed.cancelled ? 'It was cancelled: the plane did not fly it, so the carry rule has no delay to send on from it.'
      : 'Its own departure delay was under 15 min, so the carry rule has nothing to send on from it.')
    : `${isRoot ? 'Where it started. ' : ''}At ${when} this was the one fact known: it had just left ${dur(seed.dep_delay)} late.`;
  const seedCol = `<article class="col ${isRoot ? 'root' : ''} ${seed.leg_id === anchor.leg_id ? 'asked' : ''}">
      <p class="tm">${esc(fl(seed))}, due out ${esc(W.clock(seed.sched_dep_utc, seed.origin))}${seed.cancelled || seed.dep_delay == null ? '' : `, left ${esc(W.clock(atIso ?? W.addMin(seed.sched_dep_utc, seed.dep_delay), seed.origin))}`}</p>
      <h3>${esc(W.city(seed.origin))} to ${esc(W.city(seed.dest))}${seed.leg_id === anchor.leg_id ? ' (yours)' : ''}</h3>
      <p class="fig">${seed.cancelled ? 'cancelled' : esc(signed(seed.dep_delay) || '—')}${seed.cancelled ? '' : '<small>min late leaving</small>'}</p>
      <p class="tx">${esc(seedText)}</p>
      ${bankP(seed.leg_id)}
    </article>`;
  const cols = fc.legs.map((l) => {
    const x = laterWords(l, W, when);
    const yours = l.leg_id === anchor.leg_id;
    const cls = l.reached ? 'carried' : l.stop ? 'stop' : 'unreached';
    return `<article class="col nx-${cls} ${yours ? 'asked' : ''}">
      <p class="tm">${esc(x.time)}</p>
      <h3>${esc(W.city(l.origin))} to ${esc(W.city(l.dest))}${yours ? ' (yours)' : ''}</h3>
      ${x.fig != null ? `<p class="fig">${x.fig}<small>${esc(x.figNote)}</small></p>` : `<p class="fig nx-zero">0<small>min carried forward</small></p>`}
      <p class="tx">${x.lead ? `<b>${esc(x.lead)}</b> ` : ''}${esc(x.text)}</p>
      <p class="tx nx-what">What happened: <b>${esc(x.happened)}</b>.</p>
      ${bankP(l.leg_id)}
    </article>`;
  }).join('');
  return `<div class="dir-head"><h2 id="nx-h">Forward to what it reached</h2><p>${esc(sub)}</p></div>
    ${dayChart(seed, fc, anchor, W, tone)}
    <div class="cols nx-cols ${quiet ? '' : 'reveal'} ${tone}" style="--tpl:${colTemplate(1 + fc.legs.filter((l) => l.reached || l.stop).length, fc.legs.filter((l) => !l.reached && !l.stop).length)}">${seedCol}${cols}</div>
    <p class="foot">Each later flight gets the delay minus the slack in its turn: the minutes on the ground beyond the carrier’s learned minimum at that airport. A hub’s bank is its wave of connecting departures; a connection counts as impossible when the departure was due out before the flight landed (plus 30 min to connect). That is schedule only, not a passenger who missed it: BTS has no passenger data. <span class="nx-src">${esc(src(n))}</span></p>`;
}

// The plane's later legs drawn to time: scheduled above, flown below, each flown bar shaded by what was carried to it.
// A night on the ground folds into a short break, so the flights keep their width.
function dayChart(seed, fc, anchor, W, tone) {
  const legs = [seed, ...fc.legs];
  const t = (iso) => Date.parse(`${String(iso).slice(0, 19)}Z`) / 60000;
  const flownOf = (l) => (!l.cancelled && l.dep_delay != null ? [t(l.sched_dep_utc) + l.dep_delay, t(l.sched_arr_utc) + (l.arr_delay ?? l.dep_delay)] : null);
  const VW = 1200, L = 74, R = 12, H = 150;
  const x = foldedScale(legs.map((l) => { const f = flownOf(l); return [t(l.sched_dep_utc), Math.max(t(l.sched_arr_utc), f ? f[1] : 0)]; }), L, VW - R);
  const zone = anchor.origin;
  const iso = (m) => new Date(m * 60000).toISOString().slice(0, 19);
  const ticks = [];
  for (const run of x.runs) for (let m = Math.ceil(run.from / 180) * 180; m <= run.to; m += 180) ticks.push(m);
  const tiers = [];   // label rows: the right edge of the last label in each
  const bars = legs.map((l, i) => {
    const s0 = x(t(l.sched_dep_utc)), s1 = x(t(l.sched_arr_utc));
    const f = flownOf(l);
    const f0 = f ? x(f[0]) : 0, f1 = f ? x(f[1]) : 0;
    const kind = i === 0 ? 'seed' : l.reached ? 'carried' : 'calm';
    const yours = l.leg_id === anchor.leg_id;
    const name = `${l.origin}-${l.dest}`;
    const w = name.length * 6.4, cx = (s0 + s1) / 2;
    let tier = tiers.findIndex((r) => r < cx - w / 2 - 4);
    if (tier < 0) tier = tiers.length;
    tiers[tier] = cx + w / 2;
    return `<g class="nxc-leg ${kind}${yours ? ' yours' : ''}"><title>${esc(`${fl(l)} ${W.city(l.origin)} to ${W.city(l.dest)}: due out ${W.clock(l.sched_dep_utc, l.origin)}, ${l.cancelled ? 'cancelled' : late(l.dep_delay, 'left')}${i && l.reached ? `; ${l.carried} min carried to it` : ''}`)}</title>
      <rect class="sch" x="${s0.toFixed(1)}" y="46" width="${Math.max(2, s1 - s0).toFixed(1)}" height="14" rx="3"/>
      ${f ? `<rect class="flw" x="${f0.toFixed(1)}" y="76" width="${Math.max(2, f1 - f0).toFixed(1)}" height="24" rx="4"/>` : ''}
      <text class="nm" x="${cx.toFixed(1)}" y="${40 - tier * 13}" text-anchor="middle">${esc(name)}</text>
      ${yours ? `<text class="you" x="${(f ? f0 : s0).toFixed(1)}" y="116">your flight</text>` : ''}
    </g>`;
  }).join('');
  const leftAt = fc.at == null ? null : t(seed.sched_dep_utc) + seed.dep_delay;   // the instant, on this chart's clock
  const nowX = leftAt == null ? null : x(leftAt);
  const folds = x.folds.map((g) => `<g class="fold"><path d="M${(g.x - 5).toFixed(1)} 110 L${(g.x + 1).toFixed(1)} 36 M${(g.x - 1).toFixed(1)} 110 L${(g.x + 5).toFixed(1)} 36"/><text x="${g.x.toFixed(1)}" y="140" text-anchor="middle">later</text></g>`).join('');
  return `<figure class="nxchart ${tone}"><svg viewBox="0 0 ${VW} ${H}" role="img" aria-labelledby="nxc-t"><title id="nxc-t">${esc(`The plane's later flights drawn to time, scheduled above and flown below: ${legs.length} flights from ${fl(seed)} ${seed.origin} to ${seed.dest}. Your flight is ${fl(anchor)}.`)}</title>
    <text class="lane" x="0" y="57">scheduled</text><text class="lane" x="0" y="92">flown</text>
    ${ticks.filter((m) => x.folds.every((g) => Math.abs(x(m) - g.x) > 58)).map((m) => `<line class="tick" x1="${x(m).toFixed(1)}" x2="${x(m).toFixed(1)}" y1="62" y2="122"/><text class="tl" x="${x(m).toFixed(1)}" y="140" text-anchor="middle">${esc(W.clock(iso(m), zone, { dropZero: true }))}</text>`).join('')}
    ${folds}
    ${bars}
    ${nowX != null ? `<line class="now" x1="${nowX.toFixed(1)}" x2="${nowX.toFixed(1)}" y1="64" y2="124"/><text class="nowt" x="${(nowX + 5).toFixed(1)}" y="124">it left, ${esc(W.clock(iso(leftAt), seed.origin))}</text>` : ''}
  </svg><figcaption>Times in ${esc(W.city(zone))} local time; a break is a long stretch on the ground, shortened. A tinted flown bar is a flight the carried delay reached.</figcaption></figure>`;
}

function bankPanel(c, n, quiet) {
  const W = ctx.words();
  const legs = new Map([[n.seed.leg_id, n.seed], ...n.fc.legs.map((l) => [l.leg_id, l])]);
  const sum = n.bank;
  const head = `<div class="dir-head"><h2 id="nx-h">Connections it made impossible at the hub</h2>
    <p>Each arrival of this plane into a hub, and the departures of the bank (the hub’s wave of connecting flights) it was meant to feed.</p></div>`;
  const foot = `<p class="foot">A connection counts as impossible when the departure was due out before the flight arrived (plus 30 min to connect). That is schedule only, not a passenger who missed it: BTS has no passenger data. <span class="nx-src">${esc(src(n))}</span></p>`;
  if (!sum.banks.length) return `${head}<p class="nx-none">None of these flights arrived late into a hub bank.</p>${foot}`;
  const cols = sum.banks.map((b) => {
    const l = legs.get(b.leg_id) ?? {};
    const arr = l.cancelled ? 'cancelled' : late(l.arr_delay, 'arrived');
    const shown = b.exposed_flights.slice(0, 14);
    return `<article class="col nx-bankcol">
      <p class="tm">${esc(fl(l))}, ${esc(W.dayOf(l.sched_dep_utc, l.origin))}, ${esc(arr)}</p>
      <h3>${esc(W.city(l.origin))} to ${esc(W.city(b.hub))}</h3>
      <p class="fig">${b.exposed}<small>${b.exposed === b.departures ? `of ${b.departures}, all of the bank` : `of the bank’s ${b.departures}`}</small></p>
      <p class="tx">The ${esc(nameOf(b.carrier_name ?? b.carrier))} ${esc(W.clock(b.first_utc, b.hub))}-${esc(W.clock(b.last_utc, b.hub))} bank at ${esc(W.city(b.hub))}. ${b.in_utc ? `It landed at <b>${esc(W.clock(b.in_utc, b.hub))}</b>` : 'It never landed'}; these were due out before ${b.in_utc ? 'it landed, plus 30 min' : 'then'}:</p>
      <ul class="nx-deps">${shown.map((f) => `<li>${esc(f)}</li>`).join('')}${b.exposed_flights.length > shown.length ? `<li class="more">and ${b.exposed_flights.length - shown.length} more</li>` : ''}</ul>
    </article>`;
  }).join('');
  return `${head}<p class="nx-total"><b>${esc(bankNumber(sum))}.</b></p><div class="cols nx-cols ${quiet ? '' : 'reveal'}">${cols}</div>${foot}`;
}

function dayPanel() {
  const card = (h, p, href, btn) => `<article class="col nx-link"><h3>${esc(h)}</h3><p class="tx">${esc(p)}</p><p><a class="btn quiet" href="${href}">${esc(btn)}</a></p></article>`;
  return `<div class="dir-head"><h2 id="nx-h">Watch a whole day</h2><p>The same graph, every flight at once: replay the knock-on through a day, or count what a closed airport reaches.</p></div>
    <div class="cols nx-cols reveal nx-links">
      ${card('Event replay', 'Every knock-on flight in the US, 19-23 Sep, on a map: drag the time or press Play and watch it grow through the day.', '#hood-replay', 'Open the event replay')}
      ${card('Blast radius', 'Pick an airport and a radius: the cancelled departures inside it, then the flights those planes reach 1 to 4 flights later.', '#hood-blast', 'Open the blast radius')}
      ${card('The same engine on trains', 'The same rules, unchanged, on today’s Finnish commuter trains, live.', 'rail/', 'Open live trains')}
    </div>`;
}
