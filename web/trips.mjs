// Your trips on the page (spec 11 §3-§4): "Add to my trips" under an answer, the list of your trips with each flight's
// verdict, Undo of the last write, the claim file (JSON and a printable summary) and "Clear all my data". Your graph is
// a second Relate store in this tab's browser storage, owned by trips-worker.js and created by the first flight you
// add; nothing in it leaves the tab (the public graph is only read, by the public worker, for the answer itself).
import { storeExists, opfsAvailable, TRIPS_STORE } from './lib/opfs-store.mjs';
import { recordParams, legRef, decisionId, DEFAULT_TRIP } from './lib/tripstore.mjs';
import { CAUSE_WORDS, toneOf } from './lib/answer.mjs';

const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// ---- the trips worker: started only when a store exists or the first flight is added ----------------------------------
let worker = null, seq = 0;
const pending = new Map();
function ensureWorker() {
  if (worker) return worker;
  worker = new Worker(new URL('./trips-worker.js', import.meta.url), { type: 'module' });
  worker.onmessage = (ev) => {
    const m = ev.data;
    const p = pending.get(m.id);
    if (!p) return;
    pending.delete(m.id);
    (m.error ? p.reject(new Error(m.error)) : p.resolve(m));
  };
  worker.onerror = (e) => {
    for (const p of pending.values()) p.reject(new Error(`The trips worker did not start (${e.message || 'its module did not load'}).`));
    pending.clear();
  };
  return worker;
}
const op = (name, payload = {}) => new Promise((resolve, reject) => {
  const id = ++seq;
  pending.set(id, { resolve, reject });
  ensureWorker().postMessage({ id, op: name, ...payload });
});

// ---- state ---------------------------------------------------------------------------------------------------------------
const S = { q: null, answerFor: null, trips: [], commits: 0, storage: 'none yet', note: null, last: null, answer: null, busy: false };
export const HERO_LEG = '2026-09-21:OH:5376:DCA';   // the story's flight: the empty list's one-click start
const decided = () => new Set(S.trips.flatMap((t) => t.decisions.map((d) => d.decision_id)));

const DAY = (date) => new Date(`${date}T12:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
const legName = (legId, flight) => {
  const [date, carrier, number, origin] = legId.split(':');
  return `${flight ?? `${carrier}${number}`} from ${origin}, ${DAY(date)}`;
};
const verdictBadge = (d) => (d.verdict === 'not_late' ? 'Not late'
  : d.verdict === 'untraceable' ? CAUSE_WORDS.unknown.badge
    : (CAUSE_WORDS[d.cause] ?? CAUSE_WORDS.unknown).badge);
const rootLine = (d) => {
  if (d.verdict === 'not_late') return 'Arrived within 15 min: nothing to explain.';
  if (d.hops == null || !d.root_leg_id) return 'The trace ends before the delay’s start.';
  if (d.hops === 0) return 'The delay began on this flight itself.';
  return `The delay began ${d.hops} flight${d.hops > 1 ? 's' : ''} back, on ${legName(d.root_leg_id)}.`;
};
const storageWords = () => (S.storage === 'opfs' ? 'kept in this browser’s storage (OPFS)'
  : S.storage === 'memory' ? 'in this tab only (no browser storage): gone when you close it' : 'not created yet');

// ---- "Add to my trips" under the answer --------------------------------------------------------------------------------
function paintAdd() {
  const c = S.answer;
  const host = $('#answer');
  if (!host || !c?.found) return;
  let box = $('.addtrip', host);
  if (!box) {
    box = document.createElement('div');
    box.className = 'addtrip';
    box.innerHTML = '<button type="button" class="btn quiet" data-trip-act="add"></button><p class="addtrip-st" role="status" aria-live="polite"></p>';
    (host.querySelector('.meta') ?? host.lastElementChild)?.before(box);
  }
  const id = decisionId(c.id);
  const have = decided().has(id);
  const b = $('[data-trip-act=add]', box);
  b.textContent = have ? 'In your trips' : 'Add to my trips';
  b.disabled = have || S.busy;
  const st = $('.addtrip-st', box);
  if (S.last && S.last.decision_id === id) st.innerHTML = writtenNote();
  else if (have) st.innerHTML = 'Your graph already holds this flight’s verdict. <a href="#trips">Your trips</a>';
  else if (!st.dataset.keep) st.textContent = 'Keeps this flight and its verdict in a private graph in this tab; nothing you add leaves it.';
}
const writtenNote = () => `Written to your graph: Decision <code>${esc(S.last.decision_id)}</code> in ${esc(S.last.ms)} ms, committed (commit ${esc(S.last.seq)}). <button type="button" class="linkish" data-trip-act="undo">Undo</button> · <a href="#trips">Your trips</a>`;

function say(text, el) {
  if (!el) return;
  el.dataset.keep = '1';
  el.innerHTML = text;
}

async function addCurrent() {
  await addFlight(S.answer, $('#answer .addtrip-st'));
}
// The empty list's button: OH5376's answer, gathered without opening it, then the same write as under an answer.
async function addHero() {
  if (S.busy || !S.answerFor) return;
  const st = $('#trips .tt-status');
  const b = $('[data-trip-act=add-hero]');
  if (b) b.disabled = true;
  try {
    say('Reading OH5376’s answer from the public graph…', st);
    const c = await S.answerFor(HERO_LEG);
    await addFlight(c, st);
    if (S.last) say('', st);
  } catch (err) {
    say(`That did not work: ${esc(err.message)}`, st);
    if (b) b.disabled = false;
  }
}
async function addFlight(c, st) {
  if (!c?.found || S.busy) return;
  S.busy = true;
  paintAdd();
  try {
    say(`Reading the FAA programs at the root leg in the public graph…`, st);
    const waits = c.d.root ? (await S.q('root_waits', { id: c.d.root.leg_id })).rows : [];
    const tripId = S.trips.find((t) => t.name === DEFAULT_TRIP)?.id ?? `trip:${globalThis.crypto?.randomUUID?.() ?? Date.now().toString(36)}`;
    const params = recordParams({ res: c.res, d: c.d }, waits, { trip: tripId });
    say('Writing to your graph (one transaction)…', st);
    if (st !== $('#trips .tt-status')) say('', $('#trips .tt-status'));
    const r = await op('add', { trip: tripId, name: DEFAULT_TRIP, leg: legRef(c.res), params });
    if (r.already) say('Your graph already holds this flight’s verdict.', st);
    else S.last = { decision_id: r.undo.decision_id, seq: r.seq, ms: r.ms, name: legName(c.id, legRef(c.res).flight) };
    await refresh();
  } catch (err) {
    say(`That did not work: ${esc(err.message)}`, st);
  } finally {
    S.busy = false;
    paintAdd();
  }
}

async function undo(fromEl) {
  if (!S.last || S.busy) return;
  S.busy = true;
  const last = S.last;
  try {
    const r = await op('undo');
    S.last = null;
    await refresh();
    const msg = `Undone: Decision <code>${esc(last.decision_id)}</code> and what that write added are gone from your graph (${esc(r.ms)} ms, its own transaction: commit ${esc(r.seq)}).`;
    say(msg, $('#answer .addtrip-st'));
    say(msg, $('#trips .tt-status'));
  } catch (err) {
    say(`That did not work: ${esc(err.message)}`, fromEl?.closest('[role=status]') ?? $('#trips .tt-status'));
  } finally {
    S.busy = false;
    paintAdd();
    paintTrips();
  }
}

// ---- the list ------------------------------------------------------------------------------------------------------------
async function refresh() {
  const r = worker || S.storage !== 'none yet' ? await op('trips') : { trips: [], commits: 0, storage: 'none yet', note: null };
  Object.assign(S, { trips: r.trips, commits: r.commits, storage: r.storage, note: r.note });
  paintTrips();
}

function paintTrips() {
  const host = $('#tt');
  if (!host) return;
  const focused = document.activeElement?.closest?.('#tt [data-trip-act]');
  const keepFocus = focused && `[data-trip-act="${focused.dataset.tripAct}"][data-id="${focused.dataset.id ?? ''}"]`;
  const meta = `<p class="tt-meta">Your graph: ${esc(storageWords())}${S.storage !== 'none yet' ? ` · ${S.commits} commit${S.commits === 1 ? '' : 's'} to your graph (each add and each undo is one)` : ''}.</p>${S.note ? `<p class="tt-note">${esc(S.note)}</p>` : ''}`;
  const empty = `<div class="tt-empty"><p>${S.storage === 'none yet' ? 'No trips yet: your graph is created when you add a flight.' : 'No trips in your graph.'}</p>
    <p class="tt-start"><button type="button" class="btn" data-trip-act="add-hero"${S.busy ? ' disabled' : ''}>Add OH5376 (the story's flight)</button></p>
    <p class="tt-hint">Or add any flight you have looked up: open its answer under <a href="#why">Why was it late?</a> and choose “Add to my trips”.</p></div>`;
  const lastOk = S.last ? `<p class="tt-ok">${writtenNote()}</p>` : '';
  const trips = S.trips.map((t) => {
    const byLeg = new Map(t.decisions.map((d) => [d.leg_id, d]));
    return `<article class="tt-trip" data-trip="${esc(t.id)}">
      <h2>${esc(t.name)}</h2>
      <ol class="tt-legs">${t.legs.map((l) => {
        const d = byLeg.get(l.leg_id);
        return `<li data-leg-ref="${esc(l.leg_id)}">
          <div class="tt-head"><b>${esc(legName(l.leg_id, l.flight))}</b>${d ? `<span class="tt-v ${toneOf(d.verdict)}"><span class="sd"></span>${esc(verdictBadge(d))}</span>` : ''}</div>
          ${d ? `<p class="tt-why">${esc(rootLine(d))} Decision <code>${esc(d.decision_id)}</code>, commit ${esc(d.seq)}.</p>
          <p class="tt-acts"><button type="button" class="btn quiet" data-trip-act="claim" data-id="${esc(d.decision_id)}" data-trip-id="${esc(t.id)}">Download the claim</button>
            <button type="button" class="btn quiet" data-trip-act="print" data-id="${esc(d.decision_id)}" data-trip-id="${esc(t.id)}">Printable summary</button>
            <a href="?leg=${esc(l.leg_id)}#why" data-leg="${esc(l.leg_id)}">Open the answer</a></p>
          <p class="tt-claim" role="status" aria-live="polite" data-claim-for="${esc(d.decision_id)}"></p>` : '<p class="tt-why">No verdict written for this flight.</p>'}
        </li>`;
      }).join('')}</ol>
    </article>`;
  }).join('');
  $('.tt-body', host).innerHTML = `${meta}${lastOk}${trips || empty}`;
  const clear = $('[data-trip-act=clear]', host);
  if (clear) clear.hidden = S.storage === 'none yet';
  if (keepFocus) $(keepFocus, host)?.focus();
}

// ---- the claim file --------------------------------------------------------------------------------------------------------
function save(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
async function claim(btn, html) {
  const st = $(`[data-claim-for="${CSS.escape(btn.dataset.id)}"]`);
  try {
    st.textContent = 'Reading your graph…';
    const r = await op('export', { trip: btn.dataset.tripId, decision_id: btn.dataset.id });
    if (html) {
      save(`${r.name}.html`, r.html, 'text/html');
      st.innerHTML = `Saved <code>${esc(r.name)}.html</code>: the verdict, the plane’s chain with BTS’s minutes, the FAA program, the statements’ SHA-256 and the US DOT commitment. Open it and print it.`;
    } else {
      save(`${r.name}.json`, r.json, 'application/json');
      st.innerHTML = `Saved <code>${esc(r.name)}.json</code>: ${r.counts.nodes} nodes and ${r.counts.relationships} relationships from your graph${r.sha256 ? `, sha256 <code class="tt-hash">${esc(r.sha256)}</code>` : ''}. Its <code>cypher</code> field rebuilds the graph with one command: <code>relate query --database claim.rl &lt; ${esc(r.name)}.cypher</code>. It says whose delay it was; it does not say anything is owed.`;
    }
  } catch (err) {
    st.textContent = `That did not work: ${err.message}`;
  }
}

// ---- clear all -----------------------------------------------------------------------------------------------------------
async function clearAll(confirmed) {
  const box = $('#tt .tt-clear');
  if (!confirmed) {
    box.innerHTML = 'Delete your whole graph from this browser: every trip and Decision? <button type="button" class="btn" data-trip-act="clear-yes">Delete everything</button> <button type="button" class="btn quiet" data-trip-act="clear-no">Keep it</button>';
    $('[data-trip-act=clear-no]', box).focus();
    return;
  }
  try {
    const r = await op('clear');
    worker?.terminate();
    worker = null;
    S.last = null;
    const gone = r.gone && !(await storeExists(TRIPS_STORE));
    Object.assign(S, { trips: [], commits: 0, storage: 'none yet', note: null });
    paintTrips();
    paintAdd();
    say(gone ? 'Your graph is deleted from this browser: no trip, Decision or file of it is left.' : 'Your trips are cleared, but the browser kept part of the store’s folder (another tab may hold it); close other TailChain tabs and clear again.', $('#trips .tt-status'));
  } catch (err) {
    say(`That did not work: ${esc(err.message)}`, $('#trips .tt-status'));
  }
  resetClear();
}
function resetClear(focus = false) {
  const box = $('#tt .tt-clear');
  box.innerHTML = '<button type="button" class="btn quiet" data-trip-act="clear">Clear all my data</button>';
  $('[data-trip-act=clear]', box).hidden = S.storage === 'none yet';
  if (focus) $('[data-trip-act=clear]', box).focus();
}

// ---- mount -------------------------------------------------------------------------------------------------------------------
export async function mountTrips({ q, current, answerFor }) {
  S.q = q;
  S.answerFor = answerFor ?? null;
  S.answer = current?.() ?? null;   // an answer painted before this module loaded
  const host = $('#tt');
  host.innerHTML = `<p class="tt-status" role="status" aria-live="polite"></p><div class="tt-body"></div>
    <p class="tt-clear"><button type="button" class="btn quiet" data-trip-act="clear">Clear all my data</button></p>`;
  document.addEventListener('tc-answer', (e) => { S.answer = e.detail; paintAdd(); });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-trip-act]');
    if (!b) return;
    const act = b.dataset.tripAct;
    if (act === 'add') addCurrent();
    else if (act === 'add-hero') addHero();
    else if (act === 'undo') undo(b);
    else if (act === 'claim' || act === 'print') claim(b, act === 'print');
    else if (act === 'clear') clearAll(false);
    else if (act === 'clear-yes') clearAll(true);
    else if (act === 'clear-no') resetClear(true);
  });
  // "Open the answer" in a trip: show "Why was it late?" (app.js opens the leg itself, for any [data-leg])
  host.addEventListener('click', (e) => { if (e.target.closest('[data-leg]') && !(e.metaKey || e.ctrlKey || e.shiftKey)) location.hash = 'why'; });
  // a store from an earlier visit: list it; none: no worker and no WASM until the first flight is added
  if (opfsAvailable() && (await storeExists(TRIPS_STORE))) {
    S.storage = 'opfs';
    try { await refresh(); } catch (err) { say(`Your trips did not open: ${esc(err.message)}`, $('#trips .tt-status')); }
  }
  paintTrips();
  paintAdd();
}
