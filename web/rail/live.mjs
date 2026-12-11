// The live rail page's logic (17 section 5): a line-for-line port of generic/finrail.py, so the same three generic
// Cypher files run unchanged in an in-memory Relate WASM database on today's trains. No DOM: Node runs this too.
// Source: Fintraffic / digitraffic.fi, license CC 4.0 BY.

export const API = 'https://rata.digitraffic.fi/api/v1';
export const USER = 'tailchain-rail-live';
export const ATTRIBUTION = 'Source: Fintraffic / digitraffic.fi, license CC 4.0 BY';
export const THRESHOLD = 3;
export const HEAVY = 20;
export const WINDOW = 1440;
export const MIN_TURN = 8;          // the recorded week's value, fixed: not re-learned from today's few binding turns
export const NOW_MIN = 60;          // a late job that arrived this recently, or a train running late, is "late now"
export const REFRESH_MS = 5 * 60 * 1000;
export const MANUAL_MS = 60 * 1000;
export const BACKOFF_MAX_MS = 30 * 60 * 1000;
export const CACHE_KEY = 'tailchain-rail:last';
export const HEALTH_KEY = 'tailchain-rail:health';
export const RECORDED_WEEK = '2026-11-30';
export const FETCH_TIMEOUT_MS = 30000;
export const MAX_HOPS_BACK = 6;

export const backoff = (n) => Math.min(REFRESH_MS * 2 ** n, BACKOFF_MAX_MS);   // 10, 20, 30 min after 1, 2, 3+ failures

// Python's round(): half to even (Math.round is half up; split cause minutes can end in .5)
export function pyRound(x) {
  const f = Math.floor(x);
  const d = x - f;
  if (d < 0.5) return f;
  if (d > 0.5) return f + 1;
  return f % 2 === 0 ? f : f + 1;
}

// ---------------------------------------------------------------- the cause classes (finrail.py)

const CATEGORY = { H: 'controllable', J: 'controllable', K: 'controllable', V: 'controllable', M: 'controllable',
  L: 'not_controllable', P: 'not_controllable', R: 'not_controllable', S: 'not_controllable',
  T: 'not_controllable', O: 'not_controllable', I: 'not_controllable', A: 'unknown', X: 'unknown' };
const SPECIFIC = { I4: 'unknown', L1: 'unknown', L6: 'unknown', L601: 'inherited', L602: 'inherited',
  L603: 'inherited', L604: 'controllable', L605: 'controllable', L606: 'not_controllable',
  L607: 'not_controllable', L608: 'unknown', A3: 'unknown' };

export function causeClass(code) {
  for (const k of [code, code.slice(0, 2), code.slice(0, 1)]) if (Object.hasOwn(SPECIFIC, k)) return SPECIFIC[k];
  return Object.hasOwn(CATEGORY, code.slice(0, 1)) ? CATEGORY[code.slice(0, 1)] : 'unknown';
}

// ---------------------------------------------------------------- mapping (jobs_from, link)

export const mins = (a, b) => Math.floor(Date.parse(`${b}Z`) / 60000) - Math.floor(Date.parse(`${a}Z`) / 60000);

const codeOf = (c) => c.thirdCategoryCode || c.detailedCategoryCode || c.categoryCode;
const delayOf = (r) => (r.actualTime ? (r.differenceInMinutes ?? null) : null);
const clock = (s) => (s ? s.replace('Z', '').slice(0, 19) : null);
const rowKey = (r) => `${r.stationShortCode}|${r.type}|${r.scheduledTime}`;
const bump = (stats, k) => { if (stats) stats[k] = (stats[k] ?? 0) + 1; };

export function jobsFrom(trains, compositions, stats = {}) {
  const byTrain = new Map(trains.map((t) => [`${t.departureDate}|${t.trainNumber}`, t]));
  const jobs = [];
  for (const comp of compositions) {
    const t = byTrain.get(`${comp.departureDate}|${comp.trainNumber}`);
    if (!t) { bump(stats, 'compositions_without_train'); continue; }
    const rows = t.timeTableRows;
    const index = new Map();
    rows.forEach((r, n) => { const k = rowKey(r); if (!index.has(k)) index.set(k, n); });
    for (const sec of comp.journeySections ?? []) {
      const i = index.get(rowKey(sec.beginTimeTableRow));
      const k = index.get(rowKey(sec.endTimeTableRow));
      if (i === undefined || k === undefined || k <= i) { bump(stats, 'sections_unmatched'); continue; }
      const resources = [...new Set((sec.locomotives ?? []).filter((x) => x.vehicleNumber).map((x) => String(x.vehicleNumber)))].sort();
      const sub = rows.slice(i, k + 1);
      const acc = new Map();
      let base = 0;
      sub.forEach((r, n) => {
        const d = delayOf(r);
        const codes = (r.causes ?? []).filter((c) => c.categoryCode !== 'E').map(codeOf);
        if (d !== null) {
          if (n) base = Math.min(base, d);
          if (codes.length && d - base > 0) for (const c of codes) acc.set(c, (acc.get(c) ?? 0) + (d - base) / codes.length);
          if (codes.length || n === 0) base = d;
        }
      });
      const causes = {};
      for (const [c, m] of acc) if (pyRound(m) > 0) causes[c] = pyRound(m);
      const first = sub[0];
      const last = sub[sub.length - 1];
      const cancelled = Boolean(t.cancelled || first.cancelled || last.cancelled);
      let cancelCause = null;
      if (cancelled) {
        for (const r of [first, last]) {
          const own = (r.causes ?? []).filter((c) => c.categoryCode !== 'E').map(codeOf);
          if (own.length) { cancelCause = own[0]; break; }
        }
      }
      const line = t.commuterLineID || t.trainType;
      jobs.push({
        id: `${t.departureDate}:${t.trainNumber}:${first.stationShortCode}`,
        label: `${line} ${t.trainNumber} ${first.stationShortCode}→${last.stationShortCode}`,
        category: t.trainCategory ?? null, resources,
        location_from: first.stationShortCode, location_to: last.stationShortCode,
        sched_start: clock(first.scheduledTime), sched_end: clock(last.scheduledTime),
        start: clock(first.actualTime), end: clock(last.actualTime),
        start_delay_min: delayOf(first), delay_min: cancelled ? null : delayOf(last),
        cancelled, cancel_cause: cancelCause, causes,
        coded_rows: sub.reduce((s, r) => s + (r.causes ?? []).filter((c) => c.categoryCode !== 'E').length, 0),
      });
    }
  }
  return jobs;
}

const lt = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

// The default rotation rule: per resource sort by (sched_start, id); a->b link when a.location_to == b.location_from
// and 0 <= gap <= 1440; a pair shared by several resources is one link. slack = gap - minTurn.
export function link(jobs, minTurn, gap = [0, 1440]) {
  const byRes = new Map();
  for (const j of jobs) for (const r of j.resources ?? []) (byRes.get(r) ?? byRes.set(r, []).get(r)).push(j);
  const pairs = new Map();
  let dropped = 0;
  for (const r of [...byRes.keys()].sort(lt)) {
    const seq = byRes.get(r).sort((x, y) => lt(x.sched_start, y.sched_start) || lt(x.id, y.id));
    for (let n = 1; n < seq.length; n++) {
      const a = seq[n - 1];
      const b = seq[n];
      const g = mins(a.sched_end, b.sched_start);
      if (a.location_to === b.location_from && g >= gap[0] && g <= gap[1]) {
        const key = `${a.id}\u0000${b.id}`;
        if (!pairs.has(key)) pairs.set(key, { a, b, g, rs: [] });
        pairs.get(key).rs.push(r);
      } else dropped += 1;
    }
  }
  const links = [...pairs.values()].map(({ a, b, g, rs }) => ({
    a: a.id, b: b.id, resource: rs.sort(lt).join('+'), gap_min: g, slack_min: g - minTurn }));
  links.sort((x, y) => lt(x.a, y.a) || lt(x.b, y.b));
  return { links, dropped };
}

export function labelLists(codeLists) {
  const out = {};
  for (const r of codeLists['cause-category-codes'] ?? []) out[r.categoryCode] = r.categoryName;
  for (const r of codeLists['detailed-cause-category-codes'] ?? []) out[r.detailedCategoryCode] = r.detailedCategoryName;
  for (const r of codeLists['third-cause-category-codes'] ?? []) out[r.thirdCategoryCode] = r.thirdCategoryName;
  return out;
}

// trains + compositions -> {domain, causes, locations, jobs, links}: duplicates dropped, used codes labelled and
// ranked from the committed code lists (a code missing from them shows bare), locations unnamed (no stations
// request), links with the fixed MIN_TURN.
export function toGeneric(trains, compositions, codeLists = {}, source = 'Fintraffic / digitraffic.fi trains + compositions') {
  const stats = {};
  let jobs = jobsFrom(trains, compositions, stats);
  const seen = new Map();
  for (const j of jobs) seen.set(j.id, (seen.get(j.id) ?? 0) + 1);
  stats.jobs_dropped_duplicate_id = jobs.filter((j) => seen.get(j.id) > 1).length;
  jobs = jobs.filter((j) => seen.get(j.id) === 1);
  const labels = labelLists(codeLists);
  const used = [...new Set([...jobs.flatMap((j) => Object.keys(j.causes)), ...jobs.map((j) => j.cancel_cause).filter(Boolean)])].sort(lt);
  const causes = used.map((c, rank) => ({ code: c, class: causeClass(c), label: labels[c] || c, rank }));
  const locs = [...new Set(jobs.flatMap((j) => [j.location_from, j.location_to]))].sort(lt);
  const locations = locs.map((id) => ({ id, name: null, lat: null, lon: null }));
  const { links } = link(jobs, MIN_TURN);
  const domain = { name: 'finrail-digitraffic', threshold: THRESHOLD, heavy: HEAVY, window: WINDOW, source,
    licence: 'CC BY 4.0, Source: Fintraffic / digitraffic.fi',
    notes: `slack_min = scheduled gap - ${MIN_TURN} min: the median binding unit turn of the recorded week`,
    min_turn: MIN_TURN };
  return { domain, causes, locations, jobs, links, stats };
}

// Passenger trains on the move, >= 3 min late at their latest actual row, that row at most 60 min old.
export function runningLate(trains, now) {
  const out = [];
  for (const t of trains) {
    if (!['Commuter', 'Long-distance'].includes(t.trainCategory) || !t.runningCurrently || t.cancelled) continue;
    let last = null;
    for (const r of t.timeTableRows ?? []) if (r.actualTime) last = r;
    if (!last) continue;
    const d = last.differenceInMinutes ?? 0;
    const age = (now - Date.parse(last.actualTime)) / 60000;
    if (d >= THRESHOLD && age <= NOW_MIN) {
      out.push({ trainNumber: t.trainNumber, label: `${t.commuterLineID || t.trainType} ${t.trainNumber}`,
        category: t.trainCategory, delay_min: d, station: last.stationShortCode, actual_time: last.actualTime });
    }
  }
  return out.sort((a, b) => b.delay_min - a.delay_min || a.trainNumber - b.trainNumber);
}

// ---------------------------------------------------------------- the same graph in Relate WASM

const INDEXES = [
  'CREATE INDEX job_id IF NOT EXISTS FOR (j:Job) ON (j.id)',
  'CREATE INDEX job_resource IF NOT EXISTS FOR (j:Job) ON (j.resource)',
  'CREATE INDEX resource_id IF NOT EXISTS FOR (r:Resource) ON (r.id)',
  'CREATE INDEX location_id IF NOT EXISTS FOR (l:Location) ON (l.id)',
  'CREATE INDEX cause_code IF NOT EXISTS FOR (c:CauseClass) ON (c.code)',
];
const LOAD_CAUSES = 'UNWIND $rows AS r CREATE (:CauseClass {code: r.code, class: r.class, label: r.label, rank: r.rank})';
const LOAD_LOCATIONS = `UNWIND $rows AS r
CREATE (l:Location {id: r.id, name: r.name})
WITH l, r WHERE r.lat IS NOT NULL
SET l.loc = point({latitude: r.lat, longitude: r.lon})`;
const LOAD_RESOURCES = "UNWIND $rows AS r CREATE (:Resource {id: r, kind: 'unit'})";
const LOAD_JOBS = `UNWIND $rows AS r
MATCH (f:Location {id: r.location_from}), (t:Location {id: r.location_to})
CREATE (j:Job {id: r.id, label: r.label, resource: r.resource, location_from: r.location_from, location_to: r.location_to,
               sched_start: localdatetime(r.sched_start), sched_end: localdatetime(r.sched_end),
               start: CASE WHEN r.start IS NULL THEN null ELSE localdatetime(r.start) END,
               end: CASE WHEN r.end IS NULL THEN null ELSE localdatetime(r.end) END,
               start_delay_min: r.start_delay_min, delay_min: r.delay_min, cancelled: r.cancelled,
               cancel_cause: r.cancel_cause})
CREATE (j)-[:FROM]->(f)
CREATE (j)-[:TO]->(t)`;
const LOAD_USES = 'UNWIND $rows AS r MATCH (j:Job {id: r[0]}), (x:Resource {id: r[1]}) CREATE (j)-[:USES]->(x)';
const LOAD_CAUSE_RELS = `UNWIND $rows AS r MATCH (j:Job {id: r[0]}), (c:CauseClass {code: r[1]})
CREATE (j)-[:CAUSE {minutes: r[2]}]->(c)`;
const LOAD_NEXT = `UNWIND $rows AS r MATCH (a:Job {id: r[0]}), (b:Job {id: r[1]})
CREATE (a)-[:NEXT_ON_RESOURCE {resource: r[2], gap_min: r[3], slack_min: r[4]}]->(b)`;
const LOAD_DOMAIN = `CREATE (:Domain {name: $d.name, threshold: $d.threshold, heavy: $d.heavy, window: $d.window,
                 source: $d.source, licence: $d.licence, notes: $d.notes})`;

export class RelateError extends Error {}

export function exec(db, text, params, opts) {
  const env = JSON.parse(db.execute(text, params == null ? null : JSON.stringify(params), opts));
  if (env.error) throw new RelateError(env.error);
  return env;
}

export function loadGeneric(db, g, batch = 2000) {
  const each = (rows, text) => { for (let i = 0; i < rows.length; i += batch) exec(db, text, { rows: rows.slice(i, i + batch) }); };
  for (const q of INDEXES) exec(db, q);
  db.begin();
  try {
    each(g.causes, LOAD_CAUSES);
    each(g.locations, LOAD_LOCATIONS);
    each([...new Set(g.jobs.flatMap((j) => j.resources))].sort(lt), LOAD_RESOURCES);
    each(g.jobs.map((j) => ({ ...j, resource: j.resources.length ? j.resources.join('+') : null })), LOAD_JOBS);
    each(g.jobs.flatMap((j) => j.resources.map((r) => [j.id, r])), LOAD_USES);
    each(g.jobs.flatMap((j) => Object.entries(j.causes).filter(([, m]) => m > 0).map(([c, m]) => [j.id, c, m])), LOAD_CAUSE_RELS);
    each(g.links.map((l) => [l.a, l.b, l.resource, l.gap_min, l.slack_min]), LOAD_NEXT);
    exec(db, LOAD_DOMAIN, { d: { name: g.domain.name, threshold: g.domain.threshold, heavy: g.domain.heavy,
      window: g.domain.window, source: g.domain.source, licence: g.domain.licence, notes: g.domain.notes } });
    db.commit();
  } catch (err) {
    try { db.rollback(); } catch { /* failed already */ }
    throw err;
  }
}

// run one of the three generic statements with the Domain's parameters plus the given ones
export function runGeneric(db, text, params = {}) {
  const d = exec(db, 'MATCH (d:Domain) RETURN d.threshold AS threshold, d.heavy AS heavy, d.window AS window').rows[0];
  const all = { threshold: d.threshold, heavy: d.heavy, window: d.window, ...params };
  const use = Object.fromEntries(Object.entries(all).filter(([k]) => text.includes(`$${k}`)));
  return exec(db, text, use).rows;
}
export const whyQ = (db, queries, id, asOf = null) => runGeneric(db, queries.root_cause, { id, as_of: asOf })[0] ?? null;
export const blastQ = (db, queries, id) => runGeneric(db, queries.blast, { id })[0] ?? null;
export const cascadeQ = (db, queries) => runGeneric(db, queries.cascade_multiplier);

// ---------------------------------------------------------------- the questions

const jobDay = (j) => j.id.slice(0, 10);

function noteFor(job, why, root) {
  if (why.decision === 'controllable' || why.decision === 'not_controllable') return { kind: 'decided', text: null };
  const coded = root ? root.coded_rows : job.coded_rows;
  if (!why.cause_code && !coded) return { kind: 'uncoded', text: 'cause not coded yet by the operator' };
  if (!why.root_id) {
    return { kind: 'untraceable', text: job.resources.length
      ? 'coded as waiting for its unit, but no earlier job of the unit passes the delay on'
      : 'coded as waiting for its unit, and the train has no unit number to walk' };
  }
  return { kind: 'untraceable', text: `root cause ${why.cause_code ?? 'none'} is class ${why.cause_class ?? 'unknown'}` };
}

export function analyse(db, g, queries, now) {
  const byId = new Map(g.jobs.map((j) => [j.id, j]));
  const hasOut = new Set(g.links.map((l) => l.a));
  const day = g.jobs.reduce((m, j) => (jobDay(j) > m ? jobDay(j) : m), '');
  const today = g.jobs.filter((j) => jobDay(j) === day);
  const lateJobs = today.filter((j) => !j.cancelled && j.delay_min !== null && j.delay_min >= THRESHOLD)
    .sort((a, b) => lt(b.end ?? '', a.end ?? '') || lt(a.id, b.id));
  const late = lateJobs.map((job) => {
    const why = whyQ(db, queries, job.id, null);
    const root = why.root_id ? byId.get(why.root_id) : null;
    const from = root ?? job;
    let blast;
    if (!hasOut.has(from.id)) {
      blast = { id: from.id, label: from.label, delay_min: from.delay_min, cancelled: from.cancelled,
        downstream: [], reached: 0, knock_on_min: 0, no_link: true };
    } else blast = blastQ(db, queries, from.id);
    const knock = (blast?.downstream ?? []).filter((x) => x.reached).reduce((s, x) => s + (x.knock_min ?? 0), 0);
    const recent = job.end ? (now - Date.parse(`${job.end}Z`)) / 60000 <= NOW_MIN : false;
    return { id: job.id, label: job.label, delay_min: job.delay_min, end: job.end, unit: job.resources.join('+') || null,
      recent, why, blast, knock_on_reached_min: knock, note: noteFor(job, why, root) };
  });
  const cascade = cascadeQ(db, queries);
  const counts = {
    jobs: g.jobs.length, units: new Set(g.jobs.flatMap((j) => j.resources)).size, links: g.links.length,
    jobs_day: today.length, late_day: late.length, late_now: late.filter((x) => x.recent).length,
    late_with_unit: late.filter((x) => x.unit).length, late_walked: late.filter((x) => (x.why.hops ?? 0) >= 1).length,
    late_decided: late.filter((x) => x.note.kind === 'decided').length,
    late_uncoded: late.filter((x) => x.note.kind === 'uncoded').length,
    cancelled_day: today.filter((j) => j.cancelled).length,
  };
  return { day, late, cascade, counts };
}

// ---------------------------------------------------------------- fetching

export function helsinkiDate(d = new Date()) {
  return new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Helsinki', year: 'numeric', month: '2-digit', day: '2-digit' }).format(d);
}

export class HttpError extends Error {
  constructor(status) { super(`HTTP ${status}`); this.status = status; }
}

async function getJson(fetchImpl, url) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), FETCH_TIMEOUT_MS);
  try {
    const res = await fetchImpl(url, { headers: { 'Digitraffic-User': USER }, signal: ctl.signal });
    if (!res.ok) throw new HttpError(res.status);
    const body = await res.json();
    if (!Array.isArray(body)) throw new Error('Digitraffic returned no train list');
    return body;
  } finally { clearTimeout(timer); }
}

// 2 requests in parallel: trains and compositions of the Helsinki date
export async function fetchLive(fetchImpl, date = helsinkiDate()) {
  const [trains, compositions] = await Promise.all([getJson(fetchImpl, `${API}/trains/${date}`),
    getJson(fetchImpl, `${API}/compositions/${date}`)]);
  return { trains, compositions, date };
}

export async function gunzip(bytes) {
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

// the committed recorded week; decodes gzip itself unless the host already did
export async function fetchRecorded(url, fetchImpl = fetch) {
  const res = await fetchImpl(url);
  if (!res.ok) throw new HttpError(res.status);
  let bytes = new Uint8Array(await res.arrayBuffer());
  if (bytes[0] === 0x1f && bytes[1] === 0x8b) bytes = await gunzip(bytes);
  return JSON.parse(new TextDecoder().decode(bytes));
}

// ---------------------------------------------------------------- the state machine

const readJson = (store, key) => { try { const v = store?.getItem(key); return v ? JSON.parse(v) : null; } catch { return null; } };
const writeJson = (store, key, v) => { try { store?.setItem(key, JSON.stringify(v)); } catch { /* quota or private mode */ } };
const NO_HEALTH = { failures: 0, retry_at: 0, error: null };
const lastArrival = (g) => g.jobs.reduce((m, j) => (j.end && j.end > m ? j.end : m), '');

export async function refresh({ fetchImpl = globalThis.fetch, RelateDb, queries, recordedUrl, codeLists, store, now = Date.now(),
  minAgeMs = REFRESH_MS }) {
  const clockNow = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());
  let last = readJson(store, CACHE_KEY);
  let health = { ...NO_HEALTH, ...(readJson(store, HEALTH_KEY) ?? {}) };
  const due = !last || now - last.fetched_at >= minAgeMs;
  const backingOff = health.failures > 0 && now < health.retry_at;
  const timings = { fetch_ms: 0, map_ms: 0, load_ms: 0, query_ms: 0 };
  let fetched = false;
  if (due && !backingOff) {
    fetched = true;
    try {
      let t0 = clockNow();
      const live = await fetchLive(fetchImpl, helsinkiDate(new Date(now)));
      timings.fetch_ms = Math.round(clockNow() - t0);
      t0 = clockNow();
      const g = toGeneric(live.trains, live.compositions, codeLists, `Fintraffic / digitraffic.fi trains + compositions, departure date ${live.date}`);
      const running = runningLate(live.trains, now);
      timings.map_ms = Math.round(clockNow() - t0);
      last = { fetched_at: now, g, running, timings: { fetch_ms: timings.fetch_ms, map_ms: timings.map_ms } };
      writeJson(store, CACHE_KEY, last);
      health = { ...NO_HEALTH };
    } catch (err) {
      const failures = health.failures + 1;
      health = { failures, retry_at: now + backoff(failures), error: err instanceof HttpError ? `HTTP ${err.status}` : String(err.message || err) };
    }
    writeJson(store, HEALTH_KEY, health);
  }
  const failing = health.failures > 0;
  let g, running, state, asOf, source, fetchedAt = last?.fetched_at ?? null;
  if (failing && last) { state = 'stale'; g = last.g; running = last.running; asOf = last.fetched_at; source = 'cache'; }
  else if (failing) {
    state = 'recorded'; g = await fetchRecorded(recordedUrl, fetchImpl); running = [];
    asOf = Date.parse(`${lastArrival(g)}Z`); source = 'recorded'; fetchedAt = null;
  } else { state = 'live'; g = last.g; running = last.running; asOf = last.fetched_at; source = 'live'; }
  if (last && !fetched) Object.assign(timings, last.timings ?? {});
  const db = new RelateDb();
  let result;
  try {
    let t0 = clockNow();
    loadGeneric(db, g);
    timings.load_ms = Math.round(clockNow() - t0);
    t0 = clockNow();
    result = analyse(db, g, queries, asOf);
    timings.query_ms = Math.round(clockNow() - t0);
  } finally { db.free(); }
  if (state === 'live' && result.counts.late_now === 0 && running.length === 0) state = 'quiet';
  const nextAt = failing ? health.retry_at : (last ? last.fetched_at + minAgeMs : null);
  return { state, error: failing ? health.error : null, retry_at: failing ? health.retry_at : null, failures: health.failures,
    fetched, next_at: nextAt, as_of: asOf, fetched_at: fetchedAt, source, attribution: ATTRIBUTION,
    min_turn: g.domain.min_turn ?? MIN_TURN, running, timings, stats: g.stats ?? null, day: result.day, late: result.late,
    cascade: result.cascade, counts: result.counts };
}

// ---------------------------------------------------------------- one-line status

const fmt = (ms) => new Date(ms).toLocaleString('sv-SE', { timeZone: 'Europe/Helsinki', dateStyle: 'short', timeStyle: 'short' });
export const fmtTime = (ms) => new Date(ms).toLocaleTimeString('sv-SE', { timeZone: 'Europe/Helsinki', hour: '2-digit', minute: '2-digit' });

export function headline(res) {
  if (!res) return "Loading: fetching today's trains and compositions from Digitraffic…";
  const retry = res.retry_at ? ` Next try at ${fmtTime(res.retry_at)}.` : '';
  switch (res.state) {
    case 'recorded':
      return `Recorded data, not live: live feed unavailable from this network right now (${res.error}); showing the recorded week from ${RECORDED_WEEK}, its last day ${res.day}, as of its last arrival, ${fmt(res.as_of)} Helsinki time.${retry}`;
    case 'stale':
      return `Not live: live feed unavailable from this network right now (${res.error}); showing the cached fetch from ${fmt(res.fetched_at)} Helsinki time.${retry}`;
    case 'quiet':
      return `Live, as of ${fmt(res.fetched_at)} Helsinki time: no late trains right now (none ≥ ${THRESHOLD} min late arrived in the last ${NOW_MIN} min, none running late).`;
    default:
      return `Live, as of ${fmt(res.fetched_at)} Helsinki time: ${res.counts.late_now} job(s) arrived ≥ ${THRESHOLD} min late in the last ${NOW_MIN} min, ${res.running.length} train(s) running late now.`;
  }
}

// canonical JSON (sorted keys, no spaces): the whole-week parity hash of rail.test.mjs
export function canonical(v) {
  if (Array.isArray(v)) return `[${v.map(canonical).join(',')}]`;
  if (v && typeof v === 'object') return `{${Object.keys(v).sort(lt).map((k) => `${JSON.stringify(k)}:${canonical(v[k])}`).join(',')}}`;
  return JSON.stringify(v);
}
export const canonicalMapping = (jobs, links) => canonical({
  jobs: [...jobs].sort((a, b) => lt(a.id, b.id)), links: [...links].sort((a, b) => lt(a.a, b.a) || lt(a.b, b.b)) });
