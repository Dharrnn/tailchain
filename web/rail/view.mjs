// The rail page's view (09 section 7): draws the states of live.mjs. The pure line builders are exported for
// Node tests; everything that touches the DOM or the WASM lives in mount().
// Source: Fintraffic / digitraffic.fi, license CC 4.0 BY.
import { ATTRIBUTION, MANUAL_MS, REFRESH_MS, RECORDED_WEEK, THRESHOLD, fmtTime, refresh } from './live.mjs';

const HELSINKI = 'Europe/Helsinki';
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

// 'Fri 4 Dec' from 'YYYY-MM-DD'
export function dayLabel(ymd) {
  const d = new Date(`${ymd}T00:00:00Z`);
  return `${WEEKDAYS[d.getUTCDay()]} ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
}
export const helsinkiTime = (ms) => fmtTime(ms);

const why = (error) => {
  const m = /^HTTP (\d+)$/.exec(error ?? '');
  return m ? `Digitraffic answered HTTP ${m[1]}` : `The browser could not reach Digitraffic (${error})`;
};

// The page's six states, exact copy of 09 section 7: {state, headline, detail, dot}
export function stateLine(res, failed = null) {
  if (failed) return { state: 'error', headline: 'The trains did not load', detail: String(failed.message ?? failed), dot: 'red' };
  if (!res) return { state: 'loading', headline: "Loading today's Finnish trains…", detail: '', dot: 'grey' };
  const retry = res.retry_at ? ` Next try at ${helsinkiTime(res.retry_at)} Helsinki time.` : '';
  const hm = (ms) => helsinkiTime(ms);
  switch (res.state) {
    case 'live':
      return { state: 'live', headline: `Live, as of ${hm(res.fetched_at)} Helsinki time`, dot: 'amber',
        detail: `${res.counts.late_now} train journeys arrived 3 min or more late in the last hour; ${res.running.length} running late now.` };
    case 'quiet':
      return { state: 'quiet', headline: `Live, as of ${hm(res.fetched_at)} Helsinki time`, detail: 'No late trains right now.', dot: 'amber' };
    case 'stale':
      return { state: 'stale', headline: `Cached at ${hm(res.fetched_at)} Helsinki time`, dot: 'ring',
        detail: `${why(res.error)} from this network just now, so this is the last good fetch.${retry}` };
    case 'recorded':
      return { state: 'recorded', headline: 'Live feed unavailable from this network', dot: 'ring',
        detail: `${why(res.error)} from this network, so this shows the recorded week that starts ${dayLabel(RECORDED_WEEK)}: its last day, ${dayLabel(res.day)}, as of its last arrival at ${hm(res.as_of)} Helsinki time. On a network Digitraffic serves, this is today's live data.${retry}` };
    default:
      return { state: 'error', headline: 'The trains did not load', detail: `Unknown state ${res.state}`, dot: 'red' };
  }
}

const CLASS_WORD = { controllable: ["the operator's own", 'own'], not_controllable: ['outside the operator', 'outside'],
  uncoded: ['not coded yet', 'unk'], unknown: ['unknown', 'unk'] };
export const classWord = (c) => (CLASS_WORD[c] ?? CLASS_WORD.unknown)[0];

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// up to 8 cards: traced chains first, then the newest (late is already newest first; the sort is stable)
export function pickCards(late, max = 8) {
  return [...late].sort((a, b) => Number((b.why.hops ?? 0) >= 1) - Number((a.why.hops ?? 0) >= 1)).slice(0, max);
}

export function cardHtml(c, live) {
  const w = c.why;
  const chain = [...(w.chain ?? [])].reverse();
  const hops = w.hops ?? 0;
  const boxes = chain.map((j, i) => {
    const isAsked = i === chain.length - 1;
    const isRoot = w.root_id ? j.id === w.root_id : false;
    const d = j.cancelled ? 'cancelled' : `${j.delay_min} min late`;
    return `<li class="r-hop${isRoot ? ' root' : ''}${isAsked ? ' asked' : ''}"><b>${esc(j.label)}</b><span>${esc(d)}</span></li>`;
  }).join('<li class="r-arrow" aria-hidden="true">→</li>');
  let verdict;
  if (c.note.kind === 'decided') {
    const cls = w.cause_class;
    const [word, tone] = CLASS_WORD[cls] ?? CLASS_WORD.unknown;
    const where = hops >= 1 ? `Started ${hops} journey${hops === 1 ? '' : 's'} back` : 'Started on this journey';
    const m = w.cause_minutes != null ? `, ${w.cause_minutes} min` : '';
    verdict = `<p class="r-verdict"><span class="r-cls ${tone}">${esc(where)}: ${esc(word)}</span> `
      + `<span class="r-code">(operator code ${esc(w.cause_code)}, ${esc(w.cause_label)}${m})</span></p>`;
  } else verdict = `<p class="r-note">${esc(c.note.text)}</p>`;
  return `<li class="r-card"><div class="r-card-h"><span><b>${esc(c.label)}</b>, ${c.delay_min} min late${c.unit ? `, unit ${esc(c.unit)}` : ''}</span>`
    + `${live && c.recent ? '<span class="r-tag">in the last hour</span>' : ''}</div>`
    + `<ol class="r-chain" aria-label="Chain back along the train unit, oldest first">${boxes}</ol>${verdict}</li>`;
}

const CASCADE_NAME = { controllable: "The operator's own", not_controllable: 'Outside the operator', unknown: 'Unknown', uncoded: 'Not coded yet' };

export function runningHtml(res) {
  if (res.state === 'recorded') return '<p class="r-muted">Only for live data: the recorded week has no trains on the move.</p>';
  if (!res.running.length) return '<p class="r-muted">None right now.</p>';
  return `<ul class="r-run">${res.running.slice(0, 8).map((t) =>
    `<li><b>${esc(t.label)}</b>: ${t.delay_min} min late at ${esc(t.station)}</li>`).join('')}</ul>`;
}

export function cascadeHtml(res) {
  if (!res.cascade.length) return '<p class="r-muted">No late trains with a unit yet.</p>';
  return `<table class="r-table"><thead><tr><th scope="col">Where the delay began</th><th scope="col">origins</th>`
    + `<th scope="col">knock-on min</th><th scope="col">×</th></tr></thead><tbody>${res.cascade.map((r) =>
      `<tr><th scope="row">${esc(CASCADE_NAME[r.cause_class] ?? r.cause_class)}</th><td>${r.origins}</td><td>${r.knock_on_min}</td>`
      + `<td>${Number(r.multiplier).toFixed(2)}</td></tr>`).join('')}</tbody></table>`;
}

export function render(doc, res, failed = null) {
  const $ = (id) => doc.getElementById(id);
  const line = stateLine(res, failed);
  const st = $('r-state');
  st.dataset.state = line.state;
  st.innerHTML = `<span class="r-dot ${line.dot}" aria-hidden="true"></span><span><b class="r-head">${esc(line.headline)}</b>`
    + `${line.detail ? `<span class="r-detail">${esc(line.detail)}</span>` : ''}</span>`;
  if (!res) return;
  const c = res.counts;
  const day = dayLabel(res.day);
  const big = [[c.jobs_day, `train journeys on ${day}`], [c.late_day, 'arrived 3+ min late'],
    [c.late_decided, 'traced back along their unit']];
  if (res.state === 'live' || res.state === 'quiet' || res.state === 'stale') big.push([res.running.length, 'running late right now']);
  $('r-counts').innerHTML = big.map(([n, l]) => `<div class="r-big"><b>${Number(n).toLocaleString('en-US')}</b><span>${esc(l)}</span></div>`).join('');
  const t = res.timings;
  $('r-loadline').textContent = `Asked in Relate in this tab: ${c.jobs.toLocaleString('en-US')} journeys, ${c.units} train units, `
    + `${c.links.toLocaleString('en-US')} unit links loaded in ${t.load_ms} ms, every chain below in ${t.query_ms} ms.`;
  const cards = pickCards(res.late);
  $('r-cards').innerHTML = cards.length ? cards.map((x) => cardHtml(x, res.source === 'live')).join('') : '<li class="r-muted">None so far today.</li>';
  $('r-running').innerHTML = runningHtml(res);
  $('r-cascade').innerHTML = cascadeHtml(res);
}

// ---------------------------------------------------------------- the page

export async function mount(doc = document, base = import.meta.url) {
  const url = (p) => new URL(p, base);
  const $ = (id) => doc.getElementById(id);
  render(doc, null);
  let queries, codeLists, RelateDb;
  try {
    const mod = await import('../vendor/relate-wasm/relate.js');
    await mod.default({ module_or_path: url('../vendor/relate-wasm/relate_bg.wasm') });
    RelateDb = mod.RelateDb;
    const text = async (p) => { const r = await fetch(url(p)); if (!r.ok) throw new Error(`${p}: HTTP ${r.status}`); return r; };
    const [rc, bl, cm, codes] = await Promise.all([text('queries/root_cause.cypher'), text('queries/blast.cypher'),
      text('queries/cascade_multiplier.cypher'), text('data/cause-codes.json')]);
    queries = { root_cause: await rc.text(), blast: await bl.text(), cascade_multiplier: await cm.text() };
    codeLists = await codes.json();
  } catch (err) { render(doc, null, err); return; }
  const recordedUrl = url(`data/finrail-${RECORDED_WEEK}.json.gz`).href;
  const store = (() => { try { return window.sessionStorage; } catch { return null; } })();
  let timer = null;
  let manualUntil = 0;
  let busy = false;

  async function run(minAgeMs = REFRESH_MS) {
    if (busy) return;
    busy = true;
    try {
      const res = await refresh({ fetchImpl: (...a) => fetch(...a), RelateDb, queries, recordedUrl, codeLists, store, now: Date.now(), minAgeMs });
      window.__rail = res;
      render(doc, res);
      arm(res);
    } catch (err) {
      window.__rail = { state: 'error', error: String(err.message ?? err) };
      render(doc, null, err);
    } finally { busy = false; }
  }
  const visible = () => doc.visibilityState === 'visible';
  function arm(res) {
    clearTimeout(timer);
    timer = null;
    if (!visible()) return;
    const wait = Math.max(5000, (res?.next_at ?? Date.now() + REFRESH_MS) - Date.now());
    timer = setTimeout(() => run(), wait);
  }
  doc.addEventListener('visibilitychange', () => {
    if (!visible()) { clearTimeout(timer); timer = null; return; }
    run();       // due or not: refresh() fetches only when a fetch is due and no backoff runs
  });
  const btn = $('r-refresh');
  btn.addEventListener('click', async () => {
    btn.disabled = true;
    manualUntil = Date.now() + MANUAL_MS;
    await run(MANUAL_MS);
    setTimeout(() => { btn.disabled = false; }, Math.max(0, manualUntil - Date.now()));
  });
  await run();
}

export { ATTRIBUTION, THRESHOLD };
