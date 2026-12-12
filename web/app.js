// The page: boot, the worker client, routing, the lookup, the answer, the Back panel, the graph, the Cypher sheet
// and the Cypher box. Every answer is computed live: Relate 1.6.0 WASM runs the .cypher files in a worker, and
// web/lib/decision.mjs applies the same rule as the Python CLI to the rows.
import { why, decisionChain, minTurnParams, qppAgrees } from './lib/decision.mjs';
import { makeWords, words, backNumber, turnLine, btsText, fl, signed, late, dur, toneOf, pickAdvisory, programWord,
  countWord, CAUSE_WORDS, nameOf, rootMinutesText } from './lib/answer.mjs';
import { inlineParams, cellText } from './lib/cypher.mjs';
import { drawGraph } from './graph.mjs';
import { drawContext } from './ctxgraph.mjs';
import { gather, gatherContext, gatherDecided, gatherJudged, resolveFlight, keyOf } from './lib/gather.mjs';
import { forAnswer as dotFor, commitmentWords } from './lib/commitments.mjs';
import { judgedSummary, judgmentHead, citedLegs, currentOf, ledgerSummary } from './lib/ledger.mjs';
import { cardLegs, contextModel, layoutContext, precedentGroups, precedentLines, forYou } from './lib/context.mjs';
import { runBuild } from './lib/opfs-store.mjs';

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const tc = (window.__tc = { t0: performance.now() });

// ---- the worker ------------------------------------------------------------------------------------------------------
let worker, seq = 0;
const pending = new Map();
function startWorker() {
  worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
  worker.onmessage = (ev) => {
    const m = ev.data;
    if (m.id != null && pending.has(m.id)) {
      const { resolve, reject } = pending.get(m.id);
      pending.delete(m.id);
      return m.error ? reject(new Error(m.error)) : resolve(m);
    }
    if (m.type === 'progress') onProgress(m);
    else if (m.type === 'ready') onReady(m);
    else if (m.type === 'kept') onKept(m);   // [opfs] whether the graph is kept in browser storage for the next visit
    else if (m.type === 'buildreq') {   // [opfs] the build worker is started here, not inside the worker (runBuild says why)
      runBuild(() => new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }), m)
        .then((result) => worker.postMessage({ type: 'buildres', result }));
    }
    else if (m.type === 'dead' || m.type === 'loadfailed') onFailed(m.message);
  };
  worker.onerror = (e) => onFailed(`Worker failed to start: ${e.message || 'the module did not load'}`);
}
const call = (type, payload = {}) => new Promise((resolve, reject) => {
  const id = ++seq;
  pending.set(id, { resolve, reject });
  worker.postMessage({ id, type, ...payload });
});
const liveQ = (name, params) => call('query', { name, params });
// Before the store is live, the example flights answer from precomputed rows of the same calls (web/data/first.json).
let FIRST = null;
const firstLoaded = fetch(new URL('./data/first.json', import.meta.url), { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null))
  .then((j) => { FIRST = j; }).catch(() => {});
// Decisions and the agents' Judgments load last (after every day), so their statements keep using the precomputed rows
// until the whole graph is in.
const LATE = new Set(['decision', 'precedents', 'judgments', 'ledger']);
const q = (name, params) => {
  const k = keyOf(name, params);
  if ((!store.core || (LATE.has(name) && !store.full)) && FIRST?.calls && k in FIRST.calls) return Promise.resolve({ rows: FIRST.calls[k], ms: null, pre: true });
  return liveQ(name, params);
};

// ---- status: the Relate pill and the load line -----------------------------------------------------------------------
const store = { core: false, full: false, failed: null, legs: 0, meta: null, mode: 'memory' };
function pill(state, long, short) {
  const b = $('#livebadge');
  b.classList.toggle('live', state === 'live');
  b.classList.toggle('failed', state === 'failed');
  b.title = long;
  b.querySelector('.t').textContent = long;
  b.querySelector('.ts').textContent = short;
}
function loadline(text, pct, done = false) {
  const l = $('#loadline');
  l.classList.toggle('done', done);
  const lt = l.querySelector('.lt');
  lt.innerHTML = text;
  lt.title = lt.textContent;   // one line on a wide screen: the whole line on hover
  if (pct != null) l.querySelector('.bar i').style.width = `${Math.max(3, pct)}%`;
}
function onProgress(m) {
  if (store.failed) return;
  const live = store.core;
  if (!live) pill('loading', `Relate 1.6.0 is loading ${m.phase === 'hero' ? 'the story’s flights' : 'the graph'} into this tab (${m.pct ?? 0}%)`, 'Relate 1.6.0 loading');
  loadline(esc(m.message), live ? m.pct : (m.phase === 'download' ? 4 : 6 + (m.pct ?? 0) * 3));
}
function onReady(m) {
  store.core = m.core;
  store.full = m.full;
  store.legs = m.legs;
  store.meta = m.meta;
  tc.marks = m.marks;
  if (FIRST && m.meta && FIRST.demo_version !== m.meta.version) FIRST = null;
  const secs = (m.ms / 1000).toFixed(1);
  store.mode = m.store;   // [opfs]
  if (m.full) {
    tc.fullMs = Math.round(performance.now() - tc.t0);
    tc.storeReused = Boolean(m.reused);   // [opfs]
    pill('live', 'Live: Relate 1.6.0 in this tab', 'Live: Relate 1.6.0');
    loadline(`<span class="lmono">${m.reused   // [opfs] a return visit opened the stored graph read-only
      ? `Live in ${secs} s: ${m.legs.toLocaleString('en-US')} legs and everything linked to them, opened read-only from this browser’s storage (kept from your first visit; nothing downloaded).`
      : `Live in ${secs} s: ${m.legs.toLocaleString('en-US')} legs and everything linked to them, loaded into Relate 1.6.0 WASM in this tab (in memory).`}</span>`, 100, true);
    onFullGraph();
  } else {
    pill('live', 'Relate 1.6.0 live in this tab: the story’s day now, the other days next', 'Relate 1.6.0 live');
    const left = m.phases.filter((p) => !p.done).map((p) => p.label);
    loadline(`Live for ${esc(m.phases[0].label)} in ${secs} s. Loading ${esc(left.join(', '))} next…`, Math.round((100 * m.loaded) / (m.total || 1)));
  }
  if (m.phase === 'hero') onCore();
  document.dispatchEvent(new CustomEvent('tc-ready', { detail: m }));
}
// [opfs] the build worker's outcome: kept for the next visit, or why not (08 §5 "Persistence outcomes")
function onKept(m) {
  if (store.failed || !store.full) return;
  const t = $('#loadline .lt');
  t.querySelector('.kept')?.remove();
  const span = document.createElement('span');
  span.className = 'kept';
  span.textContent = m.kept === null ? ' Keeping it in this browser for your next visit…'
    : m.kept ? (m.buildMs === 0 ? ' A copy was already kept in this browser for your next visit.' : ` Kept in this browser for your next visit (written in ${(m.ms / 1000).toFixed(1)} s).`) : ` ${m.message}`;
  t.append(span);
  t.title = t.textContent;
  tc.kept = m.kept;
  if (m.kept !== null) $('#cy-mode').textContent = cyMode();
}
const cyMode = () => (store.mode === 'opfs'
  ? 'Stored graph, opened read-only from this browser’s storage: the page refuses write clauses before they reach the engine, and Relate runs it with readOnly.'
  : `In-memory store (first visit${tc.kept ? '; a copy is kept for your next visit' : ''}): the page refuses write clauses before they reach the engine, and Relate runs it with readOnly.`);
function onFailed(message) {
  store.failed = message;
  pill('failed', 'The graph did not open here', 'Not live');
  loadline(`<span style="color:var(--airline)">${esc(message)}</span>`, 0, true);
  const a = $('#answer');
  if (a.classList.contains('pending')) {
    a.innerHTML = `<p class="q">Was it the airline?</p><h2 class="a">The live store did not open in this tab.</h2><p class="sub">${esc(message)} Reload to try again.</p>`;
  }
}

// ---- words and context -----------------------------------------------------------------------------------------------
let W = makeWords({});
let TABLE = null;
const minTurn = fetch(new URL('./data/min_turn.json', import.meta.url)).then((r) => r.json()).then((t) => (TABLE = t));
// US DOT's "Commitments for Controllable Delays" table (data/dot_commitments.json, tailchain/commitments.py): quoted
// under a controllable answer. Without it the answer keeps the dashboard link alone.
let DOT = null;
const dotLoaded = fetch(new URL('./data/dot_commitments.json', import.meta.url)).then((r) => (r.ok ? r.json() : null))
  .then((t) => { DOT = t; }).catch(() => {});

async function onCore() {
  tc.liveReadyMs = Math.round(performance.now() - tc.t0);
  const { rows } = await q('airports', {});
  W = makeWords(Object.fromEntries(rows.map((a) => [a.iata, a])));
  const dates = store.meta?.dates ?? [];
  if (dates.length) {
    const sel = $('#date');
    const cur = sel.value;
    sel.innerHTML = dates.map((d) => `<option value="${d}">${+d.slice(8)} Sep ${d.slice(0, 4)}</option>`).join('');
    sel.value = dates.includes(cur) ? cur : dates[0];
  }
  $('#cy-run').disabled = false;
  $('#cy-mode').textContent = cyMode();   // [opfs]
  const queued = queuedLookup;
  queuedLookup = null;
  if (queued) await queued();
  else if (current?.pre) await openLeg(current.id, { keepUrl: true, recheck: current, marketed: current.marketed });
  // the pill's timing: the live PROFILE median of the hero's why walk
  call('profile', { name: 'why_late', params: { id: '2026-09-21:OH:5376:DCA', max_hops: 6 }, runs: 5 }).then((p) => {
    const lt = $('#livebadge .lt');
    lt.textContent = `why walk ${p.ms.toFixed(2)} ms`;
    lt.title = `PROFILE of queries/why_late.cypher on OH5376, median of ${p.runs.length} runs in this browser`;
    lt.hidden = false;
  }).catch(() => {});
}

// ---- lookup ----------------------------------------------------------------------------------------------------------
let queuedLookup = null;
let current = null;   // { id, res, d, ... }
let openSeq = 0;

function setPressed(flight, date) {
  document.querySelectorAll('#suggest .chip, #pair .pcard').forEach((b) =>
    b.setAttribute('aria-pressed', String(b.dataset.f === flight && b.dataset.d === date)));
}
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dayMonth = (d) => (/^\d{4}-\d{2}-\d{2}$/.test(d ?? '') && MONTHS[+d.slice(5, 7) - 1] ? `${+d.slice(8, 10)} ${MONTHS[+d.slice(5, 7) - 1]}` : String(d ?? ''));
const dayLabel = (d) => (/^\d{4}-\d{2}-\d{2}$/.test(d ?? '') ? `${dayMonth(d)} ${d.slice(0, 4)}` : String(d ?? ''));

function stateBox(head, sub, extra = '') {
  const a = $('#answer');
  a.className = 'answer pending';
  a.dataset.tone = '';
  a.innerHTML = `<p class="q">Was it the airline?</p><h2 class="a">${esc(head)}</h2><p class="sub">${sub}</p>${extra}`;
  for (const s of ['#chainwrap', '#steps', '#dir', '#graph']) $(s).hidden = true;
}
const suggestions = () => `<div class="actions">${[['OH5376', '2026-09-21', 'not the airline'], ['DL1018', '2026-09-20', 'the airline’s own'], ['YX3459', '2026-09-21', 'can’t tell']]
  .map(([f, d, w]) => `<button class="btn quiet" type="button" data-f="${f}" data-d="${d}">${f}, ${+d.slice(8)} Sep: ${w}</button>`).join('')}</div>`;

async function lookup(raw, date, opts = {}) {
  const text = String(raw ?? '').replace(/\s+/g, '').toUpperCase();
  setPressed(text, date);
  await Promise.all([minTurn, firstLoaded]);
  const precomputed = FIRST?.calls && Object.keys(FIRST.calls).some((k) => k.startsWith('flight_lookup|') && k.includes(`"date":"${date}"`) && k.includes(`"flight":"${String(+text.replace(/^[A-Z0-9]{2}(?=\d)/, '').replace(/\D/g, '') || 0)}"`));
  if (!store.core && !precomputed && /^([A-Z0-9]{2})?\d{1,4}$/.test(text)) {
    stateBox(`Looking up ${text} on ${dayLabel(date)}.`, 'The live store is opening in this page; the answer appears here as soon as it is open (the line above says how far it has got).');
    queuedLookup = () => lookup(raw, date, opts);
    return;
  }
  let r;
  try {
    r = await resolveFlight(text, date, q, Object.keys(TABLE.carrier));
  } catch (err) {
    stateBox('That lookup did not finish.', esc(err.message));
    return;
  }
  if (r.kind === 'bad') {
    stateBox('That is not a flight number.', 'Type the airline’s two-character code and the number, for example OH5376 or DL1018.');
  } else if (r.kind === 'none') {
    stateBox(`No flight ${r.carrier ?? ''}${r.flight} on ${dayMonth(date)} in this graph.`,
      `This graph holds every US flight BTS reports with leg dates 19-22 Sep 2026, and no airline flew or sold ${esc(`${r.carrier ?? ''}${r.flight}`)} on ${esc(dayLabel(date))}. Check the number, or try one of these.`, suggestions());
  } else if (r.kind === 'many') {
    const head = r.marketed ? `${r.carrier}${r.flight} is sold on ${countWord(r.found.length)} flights other airlines operate on ${dayLabel(date)}. Which one?`
      : r.carrier ? `${r.carrier}${r.flight} flew ${countWord(r.found.length)} legs on ${dayLabel(date)}. Which one?`
      : `${r.flight} with no airline code: ${r.found.length} flights on ${dayLabel(date)}. Which one?`;
    stateBox(head, 'A flight number is not the aircraft: each leg has its own plane’s chain.',
      `<div class="actions">${r.found.map((f) => `<button class="btn quiet" type="button" data-leg="${esc(f.leg_id)}">${esc(f.carrier + f.flight)} ${esc(W.city(f.origin))} to ${esc(W.city(f.dest))}, ${esc(W.clock(f.sched_dep_utc, f.origin))}</button>`).join('')}</div>`);
  } else {
    await openLeg(r.leg_id, { ...opts, marketed: r.marketed ?? null });
  }
}

async function openLeg(id, opts = {}) {
  const my = ++openSeq;
  await Promise.all([minTurn, firstLoaded, dotLoaded]);
  if (!store.core && !(FIRST?.calls && keyOf('why_late', { id, max_hops: 6 }) in FIRST.calls)) {
    queuedLookup = () => openLeg(id, opts);
    stateBox(`Looking up ${id}.`, 'The live store is opening in this page; the answer appears here as soon as it is open.');
    return;
  }
  const t = performance.now();
  let c;
  try {
    c = await gather(id, q, TABLE);
  } catch (err) {
    if (my === openSeq) stateBox('One live query did not finish.', esc(err.message));
    return;
  }
  if (my !== openSeq) return;
  if (!c.found) {
    stateBox(`This link's leg id "${id}" is not a leg in this data.`, 'Leg ids look like 2026-09-21:OH:5376:DCA (date:carrier:flight:origin). Type a flight above, or try one of these.', suggestions());
    return;
  }
  c.ms.total = Math.round(performance.now() - t);
  if (opts.recheck) c.same = opts.recheck.d.summary === c.d.summary;
  c.marketed = opts.marketed ?? null;
  const prev = opts.recheck ?? (current?.id === c.id ? current : null);
  current = c;
  if (c.pre) tc.firstViewMs ??= Math.round(performance.now() - tc.t0);
  else tc.firstLiveMs ??= Math.round(performance.now() - tc.t0);
  const anchor = c.res.path[0];
  renderAnswer(current, opts);
  document.dispatchEvent(new CustomEvent('tc-answer', { detail: c }));   // [trips] "Add to my trips" under the answer
  loadContext(c, prev);
  const asked = c.marketed?.flight ?? fl(anchor);   // a ticket number stays the ticket number
  setPressed(asked, id.slice(0, 10));
  $('#flight').value = asked;
  if ([...$('#date').options].some((o) => o.value === id.slice(0, 10))) $('#date').value = id.slice(0, 10);
  if (!opts.keepUrl) history.replaceState(null, '', `?flight=${asked}&date=${id.slice(0, 10)}${location.hash || '#why'}`);
  if (opts.focus) $('#answer').focus({ preventScroll: false });
}

// ---- the answer ------------------------------------------------------------------------------------------------------
function renderAnswer(c, opts = {}) {
  const { res, d } = c;
  const x = words(d, res, W, { advisory: c.advisory, tailPrev: c.tailPrev });
  const a = $('#answer');
  a.className = opts.recheck ? 'answer' : 'answer fade-in';
  a.dataset.tone = x.tone;
  const you = forYou(d.decision);
  a.innerHTML = `${c.marketed ? `<p class="sold"><span class="sold-k">Ticket number</span> ${esc(c.marketed.text)}.</p>` : ''}
    <p class="cbadge ${x.tone}"><span class="sd"></span>${esc(x.badge)}</p>
    <h2 class="a">${esc(x.headline)}</h2>
    ${x.sub ? `<p class="sub">${esc(x.sub)}</p>` : ''}
    <figure class="cx" id="cx" aria-labelledby="cx-h">
      <figcaption class="cx-cap"><span id="cx-h" class="cx-h">In the graph</span><span class="cx-key">boxes and circles are stored nodes, lines their relationships; <span class="cx-dash">dashed</span>: TailChain’s own derived Decision</span></figcaption>
      <div class="cx-svg" id="cx-svg"></div>
      <p class="cx-insp" id="cx-insp" aria-live="polite"><span class="cx-src" id="cx-src"></span></p>
    </figure>
    ${x.advisory ? `<p class="adv">${esc(x.advisory)}</p>` : ''}
    ${you ? `<p class="foryou"><b>What this means for you.</b> ${esc(you.text)}${you.link ? `<a href="${esc(you.link.href)}" target="_blank" rel="noopener">${esc(you.link.text)}</a>${esc(you.after ?? '')}` : ''}</p>` : ''}
    ${dotHtml(c)}
    <div class="decided" id="decided" hidden></div>
    <div class="judged" id="judged" hidden></div>
    <p class="subject">${esc(x.subject)}</p>
    ${x.bts ? `<p class="bts">${esc(x.bts)}</p>` : ''}
    <p class="meta"><span>${esc(x.meta)}</span><span class="src">${c.pre ? 'Precomputed rows of the same queries; checking live when Relate opens in this tab' : `Live: why_late.cypher ${c.ms.why.toFixed(1)} ms in Relate 1.6.0 WASM, this tab${c.same === true ? '; same answer as the precomputed rows' : c.same === false ? '; differs from the precomputed rows' : ''}`}</span></p>`;
  void a.offsetWidth;
  renderStrip(c, x.tone);
  const late = d.decision !== 'not_late';
  $('#steps').hidden = !late;
  $('#back .t').textContent = d.decision === 'untraceable' ? 'Back to where the trace ends' : 'Back to where it started';
  $('#back .num').textContent = backNumber(d, c.advisory);
  $('#cypher').textContent = 'The Cypher behind it';
  showBack(late && $('#back').getAttribute('aria-pressed') === 'true', opts.recheck);
  if (!late) $('#dir').hidden = true;
  if ($('#graphbtn').getAttribute('aria-pressed') === 'true' && late) showGraph(true); else showGraph(false);
  if (!c.pre) call('profile', { name: 'why_late', params: { id: c.id, max_hops: 6 }, runs: 5 }).then((p) => {
    if (current === c) $('#cypher').textContent = `The Cypher behind it, ${p.ms.toFixed(2)} ms`;
  }).catch(() => {});
}

// "What this means for you", for a controllable answer: what DOT's dashboard lists for the airline that sold it, quoted.
function dotHtml(c) {
  const dc = dotFor(c.d.decision, c.res.path[0], c.marketed ? c.marketed.flight.replace(/\d+$/, '') : c.aircraft?.sold_as, DOT);
  const x = commitmentWords(dc, DOT, c.aircraft?.operator ? nameOf(c.aircraft.operator) : null);
  if (!x) return '';
  const q = (s) => `<li>“${esc(s)}”</li>`;
  return `<div class="dotc"><p>${esc(x.lead)}</p>${x.commits.length ? `<ul class="dot-yes">${x.commits.map(q).join('')}</ul>` : ''}
    ${x.waited ? `<p class="dot-wait">${esc(x.waited)}</p>` : ''}
    ${x.not?.length ? `<p>${esc(x.notLead)}</p><ul class="dot-no">${x.not.map(q).join('')}</ul>` : ''}
    ${x.cash ? `<p>${esc(x.cash)}</p>` : ''}${x.partner ? `<p class="dot-partner">${esc(x.partner)}</p>` : ''}
    <p class="dot-cite">Quoted from the <a href="${esc(x.cite.href)}" target="_blank" rel="noopener">${esc(x.cite.text)}</a> (Commitments for Controllable Delays). It quotes what the airline says it commits to.</p></div>`;
}

function renderStrip(c, tone) {
  const { d, chain, after } = c;
  const wrap = $('#chainwrap');
  if (!chain.length) { wrap.hidden = true; return; }
  const ac = c.aircraft;
  const anchor = c.res.path[0];
  const parts = [`<b>${esc(anchor.tail)}</b>`];
  if (ac?.year_mfr || ac?.model) parts.push(`a ${esc([ac.year_mfr, ac.mfr ? titleCase(ac.mfr) : null, ac.model].filter(Boolean).join(' '))}`);
  if (ac?.operator) parts.push(`flown by ${esc(nameOf(ac.operator))}`);
  if (ac?.sold_as_name && ac.sold_as_name !== ac.operator) parts.push(`sold as ${esc(nameOf(ac.sold_as_name))}`);
  $('#chaincap').innerHTML = `The plane’s day: ${parts.join(', ')}`;
  const role = new Map(d.chain.map((h) => [h.leg_id, h]));
  const legs = [...chain, ...(after ? [{ ...after, after: true }] : [])];
  const askedAt = legs.findIndex((l) => l.leg_id === anchor.leg_id);
  const segs = [];
  legs.forEach((l, i) => {
    if (i === 0) segs.push(`<li class="stop" aria-hidden="true">${esc(l.origin)}</li>`);
    const h = role.get(l.leg_id);
    const r = h?.role === 'root' ? 'root' : h?.role === 'inherited' ? 'inh' : h?.role === 'asked' ? 'asked' : i > askedAt ? 'later' : 'plain';
    const time = W.clock(l.sched_dep_utc, l.origin);
    const fig = l.cancelled ? 'cancelled' : l.arr_delay == null ? 'no arrival' : `arrived ${signed(l.arr_delay)}${r === 'root' ? ' min' : ''}`;
    const show = r === 'root' || r === 'inh' || r === 'asked' || (l.arr_delay ?? 0) >= 15 || l.cancelled;
    let note = '';
    if (r === 'root') note = `<b>started here, ${esc((CAUSE_WORDS[d.root.cause] ?? CAUSE_WORDS.unknown).card)}</b>`;
    else if (r === 'asked') note = '<b>your flight</b>';
    else if (r === 'later' && i === askedAt + 1) note = `next flight, ${esc(dur((Date.parse(l.sched_dep_utc + 'Z') - Date.parse(anchor.sched_arr_utc + 'Z')) / 60000))} later`;
    const label = `${fl(l)} ${W.city(l.origin)} to ${W.city(l.dest)}, due out ${time}, ${l.cancelled ? 'cancelled' : late(l.arr_delay, 'arrived')}${r === 'root' ? ', where it started' : r === 'asked' ? ', your flight' : ''}`;
    segs.push(`<li class="seg ${r}" role="img" aria-label="${esc(label)}"><span class="above">${show ? esc(fig) : ''}</span><span class="bar"></span><span class="below"><span class="f">${esc(fl(l))}</span> ${esc(time)}${note ? `<br>${note}` : ''}</span></li>`);
    segs.push(`<li class="stop" aria-hidden="true">${esc(l.dest)}</li>`);
  });
  const strip = $('#strip');
  strip.className = `strip ${tone}`;
  strip.innerHTML = segs.join('');
  wrap.hidden = false;
}
// ---- the graph card and "Decided before" ---------------------------------------------------------------------------
// Painted at once from what is at hand (the precomputed rows of the same statements, or the previous paint of this
// leg), then from the live store: context.cypher as soon as the answer's legs are loaded, the Decision rows once the
// whole graph is (they load last).
function loadContext(c, prev) {
  if (prev?.id === c.id) { c.ctx ??= prev.ctx; c.decided ??= prev.decided; c.judged ??= prev.judged; }
  drawCard(c);
  drawDecided(c);
  drawJudged(c);
  gatherContext(c, q).then((r) => { if (current !== c) return; c.ctx = r; drawCard(c); })
    .catch((err) => { if (current === c) $('#cx-src').textContent = `The graph card's query did not finish: ${err.message}`; });
  refreshDecided(c);
  refreshJudged(c);
}
// The agents' Judgments ON this Decision (judgments.cypher): the card under "Decided before", and nodes in the graph card.
function refreshJudged(c) {
  gatherJudged(c, q).then((r) => { if (current !== c) return; c.judged = r; drawCard(c); drawJudged(c); })
    .catch((err) => { if (current !== c) return; c.judged = { error: err.message, rows: [] }; drawJudged(c); });
}
function refreshDecided(c) {
  gatherDecided(c, q).then((r) => { if (current !== c) return; c.decided = r; drawCard(c); drawDecided(c); })
    .catch((err) => { if (current !== c) return; c.decided = { error: err.message }; drawDecided(c); });
}

function drawCard(c) {
  const host = $('#cx-svg');
  if (!host || current !== c) return;
  const model = contextModel({ res: c.res, d: c.d, rows: c.ctx?.rows ?? [], decision: c.decided?.decision ?? null, advisory: c.advisory,
    decisionLive: Boolean(c.decided?.decision && !c.decided.pre), judgments: c.judged?.rows ?? [] });
  if (!model.nodes.length) { $('#cx').hidden = true; return; }
  $('#cx').hidden = false;
  const width = Math.max(280, Math.floor(host.clientWidth || 900));
  const L = layoutContext(model, width, { labelOf: (n) => W.city(n.props?.iata) });
  drawContext(host, $('#cx-insp'), L, { W, tone: toneOf(c.d.decision), aircraft: c.aircraft });
  const live = c.ctx && !c.ctx.pre;
  const src = !c.ctx ? 'Reading the relationships…'
    : live ? `Live: context.cypher${c.ctx.ms != null ? ` ${c.ctx.ms.toFixed(1)} ms` : ''}${c.decided?.decision && !c.decided.pre ? ' and decision.cypher' : ''} in Relate 1.6.0 WASM, this tab`
      : 'Precomputed rows of the same queries; live when Relate opens in this tab';
  const insp = $('#cx-insp');
  if (!insp.querySelector('b')) insp.innerHTML = `<span class="cx-src" id="cx-src">${esc(src)}</span> · Select a node for its properties.`;
}

function drawDecided(c) {
  const box = $('#decided');
  if (!box || current !== c) return;
  if (c.d.decision === 'not_late') { box.hidden = true; return; }
  const dd = c.decided;
  if (!dd) {
    box.hidden = false;
    box.innerHTML = '<p class="dh">Decided before</p><p class="dwait">Waiting for TailChain’s stored decisions: they load into this tab after every day of flights.</p>';
    return;
  }
  if (dd.error || !dd.decision) { box.hidden = true; return; }
  const advWord = (key) => {
    const row = (c.ctx?.rows ?? []).find((r) => r.key === key);
    const type = row?.node?.type ?? (c.advisory?.advisory === key ? c.advisory.type : null);
    return type ? `FAA ${programWord(type)}` : 'FAA program';
  };
  const lines = precedentLines(precedentGroups(dd.decision, dd.rows, 3), W.city, advWord);
  if (!lines.length) {
    box.hidden = false;
    box.innerHTML = `<p class="dh">Decided before</p><p class="dwait">TailChain has decided no earlier delay that shares this one’s root airport, FAA program or aircraft.</p>`;
    return;
  }
  const seg = (l) => {
    const p = l.decisions[0];
    const t = p ? `Opens the most recent: ${p.leg_id.split(':').slice(1, 3).join('')} ${p.leg_id.split(':')[3]}, ${+p.leg_id.slice(8, 10)} Sep` : '';
    const text = l.by === 'tail' ? `${l.total.toLocaleString('en-US')} about this plane before` : l.text;
    return p ? `<a class="dseg" href="?leg=${esc(p.leg_id)}" data-leg="${esc(p.leg_id)}" title="${esc(t)}">${esc(text)}</a>` : `<span class="dseg">${esc(text)}</span>`;
  };
  box.hidden = false;
  box.innerHTML = `<p class="dh">Decided before <span class="dsub">TailChain’s own earlier verdicts, derived from BTS records${dd.pre ? '; precomputed rows until the stored decisions load' : '; live: precedents.cypher'}</span></p>
    <p class="dline">${lines.map((l, i) => seg(l) + (i < lines.length - 1 ? '<span class="dsep" aria-hidden="true">&nbsp;·</span> ' : '')).join('')}</p>`;
}

const RUNS = 'https://github.com/Dharrnn/tailchain/tree/main/demo/ledger-runs';
function drawJudged(c) {
  const box = $('#judged');
  if (!box || current !== c) return;
  const rows = currentOf(c.judged?.rows);
  if (!rows.length) { box.hidden = true; return; }   // no agent judged it (or the query did not finish: the card says nothing)
  const models = [...new Set(rows.map((j) => j.model))];
  box.hidden = false;
  box.innerHTML = `<p class="dh">Judged by agents <span class="dsub">the Judgment Ledger: AI agents’ verdicts on TailChain’s open Decisions, stored as <code>(:Judgment)-[:ON]-&gt;(:Decision)</code>${c.judged.pre ? '; precomputed rows until they load' : '; live: judgments.cypher'}</span></p>
    <p class="jsum">${esc(judgedSummary(rows))}</p>
    <div class="jlist">${rows.map((j) => {
    const h = judgmentHead(j);
    return `<article class="jcard ${toneOf(j.verdict)}">
      <p class="jh"><b class="jby">${esc(h.by)}</b><span class="jv">${esc(h.verdict)}</span><span class="jc">${esc(h.confidence)}</span>${h.agrees ? '<span class="jo agree">agrees with TailChain</span>' : '<span class="jo">overrides TailChain</span>'}</p>
      <p class="jr">${esc(j.rationale)}</p>
      <p class="jl"><span class="jk">Cites</span>${citedLegs(j).map((l) => `<span class="jcite"><a class="jleg" href="?leg=${esc(l.leg_id)}" data-leg="${esc(l.leg_id)}" title="Open ${esc(l.leg_id)}">${esc(l.text)}</a> <span class="jrole">${esc(l.role)}, ${esc(l.where)}</span></span>`).join('')}</p>
      <p class="jm">${esc(h.commit)} in the ledger</p>
    </article>`;
  }).join('')}</div>
    <p class="jfoot">Derived, like TailChain’s Decision: ${models.length === 1 ? `every Judgment here is by one model (${esc(String(models[0]).replace(/\s*\(([^)]*)\)/, ', via $1'))}), so agreement is a consistency check, not independent proof` : 'agreement between agents is a consistency check, not proof'}. <a href="${RUNS}" target="_blank" rel="noopener">The agents’ runs (demo/ledger-runs/)</a></p>`;
}

const titleCase = (s) => String(s).toLowerCase().replace(/\b[a-z]/g, (m) => m.toUpperCase());

// ---- Back panel ------------------------------------------------------------------------------------------------------
function showBack(on, quiet = false) {
  $('#back').setAttribute('aria-pressed', String(on));
  const dir = $('#dir');
  if (!on || !current) { dir.hidden = true; return; }
  const { d, res, root, advisory } = current;
  const path = res.path;
  const k = d.root ? d.root.hops_back : -1;
  const untr = d.decision === 'untraceable';
  const rows = d.root ? path.slice(0, k + 1).reverse() : path.slice(0, Math.min(2, path.length)).reverse();
  const head = untr ? 'Back to where the trace ends' : k === 0 ? 'It started on this flight'
    : `Back ${k === 1 ? 'one flight' : `${countWord(k)} flights`} to where it started`;
  const sub = untr ? 'Each flight is checked against BTS’s own cause codes.'
    : 'Read left to right: where it started, then each turn on the ground that absorbed part of it or passed it on.';
  const added = new Map(d.chain.filter((h) => h.added).map((h) => [h.leg_id, h.added]));
  const cols = rows.map((r) => {
    const isRoot = root && r.leg_id === root.leg_id && !untr;
    const asked = r.hops === 0;
    const endOfTrace = !d.root && !asked;
    const cw = CAUSE_WORDS[d.root?.cause] ?? CAUSE_WORDS.unknown;
    let tx;
    const own = isRoot ? rootMinutesText(r, d.root?.cause) : null;
    if (isRoot) tx = `<b>${esc(cw.label)}</b>: ${own ? esc(own) : `BTS codes ${esc(r.cancelled ? `the cancellation ${r.cancel_code ?? 'without a code'}` : btsText(r))}`}${r.bts === 'agrees' ? ', and BTS agrees this is where it started.' : '.'}`;
    else if (endOfTrace) tx = `The plane came in on this flight, which ${esc(r.cancelled ? 'was cancelled' : late(r.arr_delay, 'arrived'))}: nothing upstream to follow.`;
    else tx = `BTS: ${esc(btsText(r))}.${(r.late_aircraft_min ?? 0) >= 15 ? ' Inherited: the plane arrived late.' : ''}`;
    const add = added.get(r.leg_id);
    const turn = !asked ? turnLine(r, W) : null;
    const advBox = isRoot && advisory ? `<p class="advisory">FAA advisory ${esc(advisory.num ?? advisory.advisory)} (an ATCSCC ADVZY): ${esc(advisory.airport)} ${esc(programWord(advisory.type))} ${esc(W.zulu(advisory.start_utc))}-${esc(W.zulu(advisory.end_utc))}${advisory.reason ? `, ${esc(String(advisory.reason).toLowerCase())}` : ''}${advisory.origin_in_scope && advisory.origin_artcc ? `; scope included ${esc(advisory.origin_artcc)} (${esc(/Center$/.test(advisory.origin_artcc_name ?? '') ? advisory.origin_artcc_name : `${advisory.origin_artcc_name ?? advisory.origin_artcc} Center`)}, which covers ${esc(W.city(r.origin))})` : ''}. Due out ${esc(W.zulu(r.sched_dep_utc))}, left ${esc(W.zulu(W.addMin(r.sched_dep_utc, r.dep_delay)))}: in force for part of that wait, not the whole delay. <span style="color:var(--ink-3)">Read from this store (advisory.cypher).</span></p>` : '';
    const mtNote = r.min_turn_min != null ? `${r.turn_gap_min} min scheduled, minimum ${r.min_turn_min}: ${r.slack_min} min of slack, ${r.passed_min} carried on` : null;
    return `<article class="col ${isRoot ? 'root' : ''} ${asked ? 'asked' : ''}">
      <p class="tm">${esc(fl(r))}, ${esc(W.dayOf(r.sched_dep_utc, r.origin))}, ${esc(W.clock(r.sched_dep_utc, r.origin))}</p>
      <h3>${esc(W.city(r.origin))} to ${esc(W.city(r.dest))}${asked ? ' (yours)' : ''}</h3>
      <p class="fig">${r.cancelled ? 'cancelled' : esc(signed(r.arr_delay) || '—')}${r.cancelled ? '' : '<small>min late arriving</small>'}</p>
      ${r.bts && r.bts !== 'none' ? `<p class="bts ${esc(r.bts)}">BTS ${esc(r.bts)}</p>` : ''}
      <p class="tx">${tx}${add ? ` <b>+${add.minutes} min added here</b> (BTS: ${esc(add.bts)}).` : ''}</p>
      ${advBox}
      ${turn ? `<p class="turn">${esc(turn)}</p>` : ''}
      <details><summary>Details</summary><dl>
        <dt>Due out</dt><dd>${esc(W.clock(r.sched_dep_utc, r.origin))} ${esc(W.zone(r.sched_dep_utc, r.origin))} (${esc(W.zulu(r.sched_dep_utc))})</dd>
        <dt>Left</dt><dd>${r.cancelled ? 'cancelled' : r.dep_delay == null ? 'not known' : `${esc(W.clock(W.addMin(r.sched_dep_utc, r.dep_delay), r.origin))} (${esc(W.zulu(W.addMin(r.sched_dep_utc, r.dep_delay)))}, ${esc(signed(r.dep_delay))} min)`}</dd>
        <dt>Arrived</dt><dd>${r.cancelled ? 'cancelled' : r.arr_delay == null ? 'not known' : `${esc(W.clock(W.addMin(r.sched_arr_utc, r.arr_delay), r.dest))} (${esc(W.zulu(W.addMin(r.sched_arr_utc, r.arr_delay)))}, ${esc(signed(r.arr_delay))} min)`}</dd>
        <dt>BTS minutes</dt><dd>${esc(btsText(r))}</dd>
        ${mtNote ? `<dt>Turn after it</dt><dd>${esc(mtNote)}</dd>` : ''}
        <dt>Check it</dt><dd>python -m tailchain.cli why ${esc(r.leg_id)} --json</dd>
      </dl></details>
    </article>`;
  }).join('');
  const hard = d.rules.hard_root?.leg_id;
  const rootName = d.root ? fl(path.find((p) => p.leg_id === d.root.leg_id) ?? path[0]) : null;
  const rulesLine = d.root && d.rules.agree ? `Both root rules agree: BTS’s own codes and the slack-aware walk land on ${esc(rootName)}.`
    : d.root ? `The two root rules disagree (BTS-code rule: ${esc(hard ?? 'none')}), so read it with care.`
      : 'Neither root rule (BTS’s own codes, the slack-aware walk) finds where it started.';
  dir.innerHTML = `<div class="dir-head"><h2 id="dir-h">${esc(head)}</h2><p>${esc(sub)}</p></div>
    <div class="cols ${quiet ? '' : 'reveal'} ${toneOf(d.decision)}">${cols}</div>
    <p class="foot">${rulesLine} Confidence ${esc(d.confidence)}.${d.needs_judgment ? ' Needs judgment.' : ''}</p>
    <div class="summary"><span class="lbl">TailChain’s answer, word for word as the Python CLI and its MCP tools give it (computed here from the same rows):</span>
      <blockquote>${esc(d.summary)}</blockquote>
      <code>${esc(d.verify)}</code></div>`;
  dir.querySelectorAll('.col').forEach((el, i) => { el.style.animationDelay = `${[0, 55, 100, 140, 175, 205, 230, 250][i] ?? 250}ms`; });
  dir.hidden = false;
}

function showGraph(on) {
  $('#graphbtn').setAttribute('aria-pressed', String(on));
  $('#graphbtn').textContent = on ? 'Hide the graph' : 'See it as a graph';
  const g = $('#graph');
  if (!on || !current) { g.hidden = true; return; }
  g.hidden = false;
  drawGraph($('#graphsvg'), $('#ginsp'), { res: current.res, d: current.d, W, aircraft: current.aircraft, advisory: current.advisory,
    tone: toneOf(current.d.decision) });
  $('#ginsp').textContent = 'Select a node for its properties.';
}

// ---- the Cypher sheet ------------------------------------------------------------------------------------------------
const highlight = (text) => esc(text).split('\n').map((line) => (line.trim().startsWith('//') ? `<span class="cm">${line}</span>`
  : line.replace(/\b(CYPHER|MATCH|OPTIONAL|WHERE|WITH|RETURN|ORDER BY|UNWIND|AS|AND|OR|NOT|IS NULL|IS NOT NULL|CASE|WHEN|THEN|ELSE|END|LIMIT|DESC|collect|length)\b/g, '<span class="kw">$1</span>'))).join('\n');
const showParams = (p) => JSON.stringify(Object.fromEntries(Object.entries(p).map(([k, v]) =>
  [k, v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length > 6 ? `{${Object.keys(v).length} keys}` : v])));

function rowsTable(rows, max = 50) {
  if (!rows.length) return '<p class="kv">No rows.</p>';
  const cols = Object.keys(rows[0]);
  return `<div class="tablewrap"><table class="rt"><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.slice(0, max)
    .map((r) => `<tr>${cols.map((c) => `<td>${esc(cellText(r[c]))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

async function openSheet() {
  if (!current) return;
  const c = current;
  const sheet = $('#sheet');
  $('#sheet-lead').textContent = store.core
    ? 'Each query runs in Relate 1.6.0 (WASM) in a worker in this page. PROFILE timings are measured here, now.'
    : 'The live store is still opening: PROFILE runs once the store is open.';
  const anchor = c.res.path[0];
  const blocks = [
    ['why_late', { id: c.id, max_hops: 6 }, 'The path back along the aircraft; the page applies the root rule (web/lib/decision.mjs, the same rule as the Python CLI) to its rows.'],
    ['chain', { tail: anchor.tail, date: c.id.slice(0, 10) }, 'The plane’s day: every leg the same tail flew that date, with the NEXT_ON_TAIL gap to the next one.'],
    ['aircraft', { id: c.id }, 'The aircraft flying the leg (FLOWN_BY), its FAA model (OF_MODEL), who operated it and who sold it.'],
  ];
  if (c.root && !c.root.cancelled && c.d.decision !== 'untraceable') blocks.push(['advisory', { id: c.root.leg_id }, 'The FAA ground stops and delay programs at where the root was bound, in force while it waited.']);
  const cardIds = cardLegs(c.res, c.d).map((l) => l.leg_id);
  if (cardIds.length) blocks.push(['context', { ids: cardIds }, 'The graph card: what each shown flight links to (aircraft, airports, hub banks, FAA advisories), one row per relationship.']);
  if (c.d.decision !== 'not_late') {
    blocks.push(['decision', { id: c.id }, 'TailChain’s stored Decision about this flight (derived, not BTS data): its verdict, ROOTED_AT, VIA and CITES.']);
    blocks.push(['precedents', { id: c.id }, 'The Decisions written before this one that share its root airport, an FAA program it cites, or its aircraft: the “Decided before” line.']);
    if (currentOf(c.judged?.rows).length) blocks.push(['judgments', { id: c.id }, 'The agents’ Judgments ON this Decision (the Judgment Ledger), the legs each CITES_LEG, and TailChain’s own verdict: the “Judged by agents” card.']);
  }
  const body = $('#sheet-body');
  body.innerHTML = blocks.map(([name], i) => `<section class="qblock" id="qb-${i}"><h3>${name}.cypher</h3><p>${esc(blocks[i][2])}</p><div class="qb-in"><p class="kv">Loading…</p></div></section>`).join('')
    + '<section class="qblock" id="qb-qpp"><h3>The same root in one statement: why_root_qpp.cypher</h3><p>A Cypher 25 quantified path walks back while each inbound passes 15 min or more on, after the spare time on the ground over the learned minimum turn; the deepest hop reached is the root.</p><div class="qb-in"><p class="kv">Loading…</p></div></section>';
  if (!sheet.open) sheet.showModal();
  blocks.forEach(async ([name, params], i) => {
    const el = body.querySelector(`#qb-${i} .qb-in`);
    try {
      const [{ text }, r] = await Promise.all([call('text', { name }), q(name, params)]);
      el.innerHTML = `<p class="prof">PROFILE: measuring…</p>
        <p class="kv">Parameters: <code>${esc(showParams(params))}</code></p>
        <pre class="code">${highlight(text.trimEnd())}</pre>
        <details class="rows"><summary>Rows (${r.rows.length})</summary>${rowsTable(r.rows)}</details>`;
      const p = await call('profile', { name, params, runs: 5 });
      el.querySelector('.prof').innerHTML = `Median of ${p.runs.length} PROFILE runs: <b>${p.ms.toFixed(2)} ms</b> in the engine, ${p.rows} row${p.rows === 1 ? '' : 's'} (Relate 1.6.0 WASM, this browser).`;
      if (p.plan) el.querySelector('.rows').insertAdjacentHTML('afterend', `<details class="plan"><summary>The PROFILE plan</summary><pre class="code">${esc(p.plan.join('\n'))}</pre></details>`);
    } catch (err) {
      el.innerHTML = `<p class="kv">${esc(err.message)}</p>`;
    }
  });
  const el = body.querySelector('#qb-qpp .qb-in');
  try {
    const params = { id: c.id, max_hops: 6, threshold: 15, ...minTurnParams(TABLE) };
    const [{ text }, r] = await Promise.all([call('text', { name: 'why_root_qpp' }), q('why_root_qpp', params)]);
    const got = r.rows[0]?.root_leg_id ?? null;
    const agree = qppAgrees(c.res, got);
    const resRoot = c.res.root;
    const verdict = agree === null ? `Not covered: the root ${resRoot.leg_id} is a cancellation, which this query does not walk to.`
      : agree ? `It names the same root as the page’s rule: ${got ?? 'no upstream root (none on both sides)'}.`
        : `It names ${got ?? 'no root'}; the page’s rule names ${resRoot?.leg_id ?? 'no root'}.`;
    el.innerHTML = `<p class="prof"><b>${esc(verdict)}</b></p><p class="prof qp">PROFILE: measuring…</p>
      <p class="kv">Parameters: <code>${esc(showParams(params))}</code></p><pre class="code">${highlight(text.trimEnd())}</pre>`;
    const p = await call('profile', { name: 'why_root_qpp', params, runs: 5 });
    el.querySelector('.qp').innerHTML = `Median of ${p.runs.length} PROFILE runs: <b>${p.ms.toFixed(2)} ms</b> in the engine, ${p.rows} row${p.rows === 1 ? '' : 's'} (Relate 1.6.0 WASM, this browser).`;
  } catch (err) {
    el.innerHTML = `<p class="kv">${esc(err.message)}</p>`;
  }
}

// ---- Under the hood --------------------------------------------------------------------------------------------------
const HERO = '2026-09-21:OH:5376:DCA';
const EXAMPLES = [
  ['Why is OH5376 late? (reverse tail walk)', `// Walk back along the aircraft from the hero flight, oldest leg first.
MATCH (l:Leg {id: '${HERO}'})
MATCH p = (l)<-[:NEXT_ON_TAIL*1..6]-(u:Leg)
RETURN length(p) AS hops, u.id AS leg, u.origin AS from, u.dest AS to,
       u.arr_delay AS arr_delay, u.nas_min AS nas_min, u.late_aircraft_min AS late_aircraft_min
ORDER BY hops DESC`],
  ['Blast radius: cancellations within 300 km of PHL', `// Airports inside 300 km of PHL (point.distance), their cancelled departures on 2026-09-21 (UTC),
// and the legs those aircraft reach 1 to 4 hops later.
WITH point({latitude: 39.8719, longitude: -75.2411}) AS phl
MATCH (a:Airport) WHERE point.distance(a.loc, phl) <= 300000
MATCH (c:Leg)-[:FROM]->(a)
WHERE c.cancelled AND c.sched_dep_utc >= localdatetime('2026-09-21T00:00:00')
  AND c.sched_dep_utc < localdatetime('2026-09-21T23:59:00')
OPTIONAL MATCH (c)-[:NEXT_ON_TAIL*1..4]->(d:Leg)
RETURN a.iata AS airport, round(point.distance(a.loc, phl) / 1000.0) AS km,
       count(DISTINCT c) AS cancelled, count(DISTINCT d) AS downstream_legs
ORDER BY cancelled DESC`],
  ['PROFILE the reverse tail walk', `PROFILE
MATCH (l:Leg {id: '${HERO}'})<-[:NEXT_ON_TAIL*1..6]-(u:Leg)
RETURN u.id AS leg, u.arr_delay AS arr_delay`],
  ['One aircraft, one day (N613NN)', `MATCH (l:Leg {tail: 'N613NN'}) WHERE l.date = date('2026-09-21')
RETURN l.carrier + l.flight AS flight, l.origin AS from, l.dest AS to,
       toString(l.sched_dep_utc) AS sched_dep_utc, l.arr_delay AS arr_delay
ORDER BY sched_dep_utc`],
  ['A write, refused', `// Relate classifies this as a write, so the read-only box refuses it before it runs.
MATCH (l:Leg {id: '${HERO}'}) SET l.arr_delay = 0 RETURN l`],
];

function mountHood() {
  const ex = $('#cy-examples');
  ex.innerHTML = EXAMPLES.map(([t], i) => `<button type="button" class="chip" data-ex="${i}">${esc(t)}</button>`).join('');
  ex.addEventListener('click', (e) => {
    const b = e.target.closest('[data-ex]');
    if (!b) return;
    $('#cy-text').value = EXAMPLES[+b.dataset.ex][1];
    classifyNow();
  });
  $('#cy-text').value = EXAMPLES[0][1];
  let timer;
  $('#cy-text').addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(classifyNow, 300); });
  $('#cy-text').addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); runBox(); } });
  $('#cy-run').addEventListener('click', runBox);
}
const KINDS = { r: 'read (r)', w: 'write (w)', rw: 'read and write (rw)', s: 'schema (s)' };
async function classifyNow() {
  if (!store.core) return;
  try {
    const c = await call('classify', { text: $('#cy-text').value });
    $('#cy-type').textContent = c.error ? `Relate cannot parse it yet: ${c.error.split('\n')[0]}`
      : c.queryType === 'r' ? 'Relate: read (r)' : `Relate: ${KINDS[c.queryType] ?? c.queryType}: this box runs reads only`;
  } catch { /* the store is not ready */ }
}
async function runBox() {
  if (!store.core) return;
  const st = $('#cy-status');
  st.className = 'cystatus';
  st.textContent = store.full ? 'Running…' : 'Waiting for the rest of the graph to load in this tab (first visit only: the story’s flights came first, the other days follow); it runs then…';
  $('#cy-result').innerHTML = '';
  $('#cy-plan-wrap').hidden = true;
  const timer = setTimeout(() => { st.textContent = 'Still running… Relate stops a statement after 15 s.'; }, 5000);
  try {
    const r = (await call('cypher', { text: $('#cy-text').value })).result;
    clearTimeout(timer);
    if (r.error) {
      st.className = 'cystatus err';
      st.textContent = r.refused ? r.error : `Error: ${r.error}`;
      return;
    }
    st.textContent = `${r.total} row${r.total === 1 ? '' : 's'}${r.total > r.rows.length ? `, first ${r.rows.length} shown` : ''}; ${r.ms.toFixed(2)} ms in Relate WASM${r.plan ? '; plan below' : ''}`;
    if (r.plan) { $('#cy-plan').textContent = r.plan.join('\n'); $('#cy-plan-wrap').hidden = false; $('#cy-plan-wrap').open = true; }
    $('#cy-result').innerHTML = rowsTable(r.rows, 200);
  } catch (err) {
    clearTimeout(timer);
    st.className = 'cystatus err';
    st.textContent = `Error: ${err.message}`;
  }
}
async function onFullGraph() {
  if (current?.decided?.pre) refreshDecided(current);
  if (current?.judged?.pre || current?.judged?.error) refreshJudged(current);
  q('ledger', {}).then(({ rows }) => {
    const sum = ledgerSummary(rows[0]);
    if (!sum) { $('#ledger-lede').textContent = 'This store holds no Judgment Ledger.'; return; }
    $('#ledger-lede').textContent = `${sum.head}, counted live in this tab (ledger.cypher).`;
    $('#ledger-lines').innerHTML = sum.lines.map((l) => `<li>${esc(l)}</li>`).join('');
  }).catch((err) => { $('#ledger-lede').textContent = `The ledger's counts did not load (${err.message}).`; });
  try {
    const [labels, types] = await Promise.all([q('store_labels', {}), q('store_types', {})]);
    const n = labels.rows.reduce((s, r) => s + r.n, 0), m = types.rows.reduce((s, r) => s + r.n, 0);
    $('#store-lede').textContent = `${n.toLocaleString('en-US')} nodes and ${m.toLocaleString('en-US')} relationships, counted live in this tab (store_labels.cypher, store_types.cypher).`;
    $('#counts-labels').innerHTML = labels.rows.map((r) => `<div><span>:${esc(r.label)}</span><b>${r.n.toLocaleString('en-US')}</b></div>`).join('');
    $('#counts-types').innerHTML = types.rows.map((r) => `<div class="rel"><span>${esc(r.type)}</span><b>${r.n.toLocaleString('en-US')}</b></div>`).join('');
  } catch (err) {
    $('#store-lede').textContent = `The counts did not load (${err.message}).`;
  }
  classifyNow();
}

// ---- routing ---------------------------------------------------------------------------------------------------------
function route() {
  const sec = location.hash.startsWith('#hood') ? 'hood' : location.hash.startsWith('#trips') ? 'trips' : 'why';   // [trips]
  document.body.dataset.sec = sec;
  $('#why').hidden = sec !== 'why';
  $('#hood').hidden = sec !== 'hood';
  $('#trips').hidden = sec !== 'trips';   // [trips]
  document.querySelectorAll('.secnav a').forEach((a) => (a.dataset.sec === sec ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')));
  if (location.hash.length > 5 && sec === 'hood') document.getElementById(location.hash.slice(1))?.scrollIntoView();
  else window.scrollTo(0, 0);
}

function boot() {
  startWorker();
  // [opfs] send the demo version (first.json's) so a return visit can open the stored graph before any download
  firstLoaded.then(() => call('open', { dataUrl: 'data/demo.json', persist: true, version: FIRST?.demo_version ?? null }))
    .catch((err) => onFailed(err.message));
  mountHood();
  // [trips] the private store, in its own worker; answerFor gathers a flight's answer without opening it (the empty list's button)
  const answerFor = async (id) => { await Promise.all([minTurn, firstLoaded]); return gather(id, q, TABLE); };
  import('./trips.mjs').then((t) => t.mountTrips({ q: liveQ, current: () => current, answerFor }))
    .catch((err) => { $('#tt').textContent = `Your trips did not load (${err.message}).`; });
  import('./forward.mjs').then((f) => f.mountNext({ q, words: () => W, table: () => TABLE, current: () => current }))   // [next] What happens next?
    .catch((err) => console.warn('What happens next? did not load', err));
  import('./map.mjs').then((m) => m.mountMaps({ q, store: () => store, openLeg: (id) => { location.hash = '#why'; openLeg(id, { focus: true }); } }))   // [maps]
    .catch((err) => { $('#hood-blast').textContent = `The map tools did not load (${err.message}).`; });
  route();
  window.addEventListener('hashchange', route);
  $('#lookup').addEventListener('submit', (e) => { e.preventDefault(); lookup($('#flight').value, $('#date').value, { focus: true }); });
  $('#flight').addEventListener('input', (e) => { e.target.value = e.target.value.toUpperCase(); });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-f][data-d]');
    if (b) { lookup(b.dataset.f, b.dataset.d, { focus: e.detail === 0 }); return; }
    const leg = e.target.closest('[data-leg]');
    if (leg && (e.metaKey || e.ctrlKey || e.shiftKey)) return;   // a "Decided before" link opened in a new tab
    if (leg) { e.preventDefault(); openLeg(leg.dataset.leg, { focus: true }); }
  });
  $('#back').addEventListener('click', () => showBack($('#back').getAttribute('aria-pressed') !== 'true'));
  $('#graphbtn').addEventListener('click', () => showGraph($('#graphbtn').getAttribute('aria-pressed') !== 'true'));
  $('#cypher').addEventListener('click', openSheet);
  $('#sheet-x').addEventListener('click', () => $('#sheet').close());
  $('#sheet').addEventListener('click', (e) => { if (e.target === $('#sheet')) $('#sheet').close(); });
  $('#sheet').addEventListener('close', () => $('#cypher').focus());
  $('#sheet-own').addEventListener('click', () => {
    $('#sheet').close();
    if (current) {
      const t = `// queries/why_late.cypher, with $id = '${current.id}' and $max_hops = 6 inlined\n// (the page sends the same text with them as parameters). Prefix PROFILE to see the plan.\n`;
      call('text', { name: 'why_late' }).then(({ text }) => {
        $('#cy-text').value = t + inlineParams(text.split('\n').filter((l) => !l.trim().startsWith('//')).join('\n').trim(), { id: current.id, max_hops: 6 });
        classifyNow();
        if (store.core) runBox();
      });
    }
  });
  let rz;
  window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (!$('#graph').hidden) showGraph(true); if (current) drawCard(current); }, 150); });
  // deep links: ?leg=<id> or ?flight=DL1018&date=2026-09-20
  const p = new URLSearchParams(location.search);
  if (p.get('leg')) {
    const leg = p.get('leg');
    if (!/^\d{4}-\d{2}-\d{2}:[A-Z0-9]{2}:\d{1,4}:[A-Z]{3}$/.test(leg)) {
      stateBox(`This link's leg id "${leg}" is not a leg id.`, 'Leg ids look like 2026-09-21:OH:5376:DCA (date:carrier:flight:origin); or link with ?flight=DL1018&date=2026-09-20. Type a flight above, or try one of these.', suggestions());
    } else openLeg(leg, { keepUrl: true });
  } else if (p.get('flight') || p.get('date')) {
    if (!p.get('flight') || !p.get('date')) stateBox('This link needs both a flight and a date.', `For example ?flight=DL1018&date=2026-09-20 (got flight "${esc(p.get('flight') ?? '')}", date "${esc(p.get('date') ?? '')}"). Type a flight above, or try one of these.`, suggestions());
    else lookup(p.get('flight'), p.get('date'), { keepUrl: true });
  } else {
    lookup('OH5376', '2026-09-21', { keepUrl: true });
  }
  if (p.get('graph') === '1') showGraph(true);
}
boot();
