// The public store's worker (spec 08 §2-§6): Relate 1.6.0 WASM, loaded from data/demo.json.gz in phases (the hero's
// day and aircraft first, in one transaction), then the other days autocommitted while the page is already live.
// No static ./lib/ imports: the modules are revalidated, then imported dynamically (a stale cached engine.mjs with a
// newer worker.js once killed the worker before its first message).
import init, { RelateDb } from './vendor/relate-wasm/relate.js';
import { isWasmTrap } from './vendor/relate-wasm/trap.js';

const LIBS = ['./lib/engine.mjs', './lib/cypher.mjs', './lib/opfs-store.mjs'];
let engine, cypher, opfs;
const libs = Promise.all(LIBS.map((u) => fetch(new URL(u, import.meta.url), { cache: 'no-cache' }).catch(() => {})))
  .then(() => Promise.all([import('./lib/engine.mjs'), import('./lib/cypher.mjs'), import('./lib/opfs-store.mjs')]))
  .then(([e, c, o]) => {
    engine = e; cypher = c; opfs = o;
    // [opfs] before any store opens: the write() guard (14 §8) and read-only handles for sharing (08 §5)
    opfs.guardSyncWrites(self.FileSystemSyncAccessHandle?.prototype);
    opfs.patchReadOnlyHandles(self.FileSystemFileHandle?.prototype);
  });

const post = (m) => self.postMessage(m);
const state = { db: null, plan: null, reach: null, done: [], full: false, failed: null, dead: null, opened: null,
  texts: new Map(), loaded: 0, total: 0, t0: 0,
  // [opfs] where the graph lives: 'memory' (first visit) or 'opfs' (opened read-only from browser storage)
  mode: 'memory', readOnly: false, info: null, raw: null, kept: null, ledger: null };
let waiters = [];

// ---- query texts: the page's own in web/queries/, the rest from the shared queries/ ------------------------------
// Naming the page's own up front means no probe 404s (each shows as a console error); an unlisted name tries both.
const WEB_QUERIES = new Set(['advisory', 'aircraft', 'airports', 'bank', 'context', 'events', 'forward', 'judgments', 'ledger', 'legs', 'replay', 'store_labels', 'store_schema', 'store_types', 'weather',
  'x_aircraft', 'x_airports', 'x_artcc', 'x_banks', 'x_carriers', 'x_exposed', 'x_faa', 'x_leg', 'x_model', 'x_next', 'x_prev', 'x_scope', 'x_weather']);
async function textOf(name) {
  if (!/^[a-z_0-9]+$/.test(name)) throw new Error(`not a query name: ${name}`);
  if (state.texts.has(name)) return state.texts.get(name);
  for (const dir of WEB_QUERIES.has(name) ? ['./queries/'] : ['../queries/', './queries/']) {
    const r = await fetch(new URL(`${dir}${name}.cypher`, import.meta.url), { cache: 'no-cache' }).catch(() => null);
    if (r?.ok) {
      const t = await r.text();
      state.texts.set(name, t);
      return t;
    }
  }
  throw new Error(`No query file ${name}.cypher in web/queries/ or queries/`);
}

// ---- readiness: a message waits only for the phases holding the legs it can read ----------------------------------
function ready(name, params) {
  if (state.full) return true;
  if (!state.plan || !state.done[0]) return false;
  const legs = name ? state.reach(name, params) : null;
  if (legs === null) return false;
  return legs.every((id) => { const p = state.plan.phaseOf.get(id); return p == null || state.done[p]; });
}
function waitFor(name, params) {
  if (state.failed) return Promise.reject(new Error(state.failed));
  if (ready(name, params)) return Promise.resolve(0);
  const t = performance.now();
  inflight--;   // a message waiting for data must not hold the loader that brings it
  return new Promise((resolve, reject) => waiters.push({ name, params,
    resolve: () => { inflight++; resolve(performance.now() - t); }, reject: (e) => { inflight++; reject(e); } }));
}
function wake() {
  const keep = [];
  for (const w of waiters) (ready(w.name, w.params) ? w.resolve() : keep.push(w));
  waiters = keep;
}

// ---- loading -------------------------------------------------------------------------------------------------------
async function fetchDemo(dataUrl) {
  let r = await fetch(new URL(`${dataUrl}.gz`, import.meta.url));
  if (r.status === 404) r = await fetch(new URL(dataUrl, import.meta.url));
  if (!r.ok) throw new Error(`could not download ${dataUrl}.gz (HTTP ${r.status})`);
  const total = Number(r.headers.get('content-length')) || 0;
  const reader = r.body.getReader();
  const parts = [];
  let got = 0, lastPost = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    got += value.byteLength;
    if (performance.now() - lastPost > 200) {
      lastPost = performance.now();
      progress(`Downloading the demo graph (75k legs)… ${total ? Math.round((100 * got) / total) + '%' : `${(got / 1e6).toFixed(1)} MB`}`, 'download', 0);
    }
  }
  state.raw = new Blob(parts);   // [opfs] kept for the build worker: no second download
  progress('Reading the demo graph…', 'download', 0);
  return decodeDemo(state.raw);
}
async function decodeDemo(blob) {
  let bytes = blob;
  const head = new Uint8Array(await bytes.slice(0, 2).arrayBuffer());
  if (head[0] === 0x1f && head[1] === 0x8b) bytes = await new Response(bytes.stream().pipeThrough(new DecompressionStream('gzip'))).blob();
  return JSON.parse(await bytes.text());
}

let lastProgress = 0;
function progress(message, phase, pct, force = false) {
  const now = performance.now();
  if (!force && now - lastProgress < 250) return;
  lastProgress = now;
  post({ type: 'progress', message, phase, loaded: state.loaded, total: state.total, pct });
}

const pctOf = () => (state.total ? Math.round((100 * state.loaded) / state.total) : 0);
function readyMsg(phase) {
  const phases = state.plan.phases.map((p, i) => ({ name: p.name, label: p.label, legs: p.legs.length, done: Boolean(state.done[i]) }));
  post({ type: 'ready', phase, core: Boolean(state.done[0]), full: state.full, phases, loaded: state.loaded,
    total: state.total, store: state.mode, kept: state.kept?.kept ?? false, readOnly: state.readOnly, legs: state.plan.rows.length,
    dates: state.demo?.meta?.dates ?? [], meta: state.demo?.meta ?? null, ms: Math.round(performance.now() - state.t0), marks: state.marks });
}

// The Judgment Ledger's agents' Judgments (data/ledger.json.gz, web/export/export_ledger.py), loaded after the Decisions
// they are ON. A failed download leaves them out of this tab and keeps nothing in storage, so the next visit tries again.
async function fetchLedger() {
  try {
    const r = await fetch(new URL('data/ledger.json.gz', import.meta.url));
    if (!r.ok) return null;
    const ledger = await decodeDemo(await r.blob());
    return ledger?.judgments?.length ? ledger : null;
  } catch {
    return null;
  }
}

const yieldNow = () => new Promise((r) => setTimeout(r, 0));
// The page's reads come first: while a message is in flight, or one arrived in the last 250 ms, the loader waits.
let inflight = 0, lastMsg = 0;
async function politeYield() {
  await yieldNow();
  while (inflight > 0 || performance.now() - lastMsg < 250) await new Promise((r) => setTimeout(r, 20));
}

async function load(dataUrl) {
  state.t0 = performance.now();
  progress('Downloading the demo graph (75k legs)…', 'download', 0, true);
  const [demo, ledger] = await Promise.all([fetchDemo(dataUrl), fetchLedger()]);
  state.ledger = ledger;
  state.marks = { parsed: Math.round(performance.now() - state.t0) };
  state.demo = demo;
  const plan = engine.planLoad(demo);
  state.plan = plan;
  state.reach = engine.reacher(demo, plan.rows);
  const db = new RelateDb();
  state.db = db;
  const all = plan.phases.map((_, i) => engine.phaseSteps(demo, plan, i));
  const dec = [...engine.decisionSteps(demo), ...engine.ledgerSteps(ledger)];   // the Judgments after the Decisions
  state.total = [...all.flat(), ...dec].reduce((s, x) => s + x.n, 0);
  // Phase 0: one transaction, run to its commit with no awaits (a read inside an open load transaction fails it).
  const p0 = plan.phases[0];
  progress(`Loading ${p0.label} first (${p0.legs.length.toLocaleString('en-US')} legs with everything linked to them)…`, 'hero', 0, true);
  db.begin();
  try {
    for (const s of all[0]) {
      s.fn(db);
      state.loaded += s.n;
      progress(`Loading ${p0.label} first (${p0.legs.length.toLocaleString('en-US')} legs with everything linked to them)… ${pctOf()}%`, 'hero', pctOf());
    }
    engine.run(db, engine.META_CREATE, { version: engine.storeKey(demo.meta ?? {}), dates: demo.meta?.dates ?? [], legs: plan.rows.length });
    db.commit();
  } catch (err) {
    try { db.rollback(); } catch { /* failed already */ }
    throw err;
  }
  state.marks.phase0 = Math.round(performance.now() - state.t0);
  state.done[0] = true;
  readyMsg('hero');
  wake();
  // The other days, autocommitted statement by statement, yielding so the page's reads interleave.
  try {
    for (let i = 1; i < plan.phases.length; i++) {
      let t = performance.now();
      for (const s of all[i]) {
        s.fn(db);
        state.loaded += s.n;
        progress(`Live: ${p0.label}. Loading ${plan.phases[i].label} (${pctOf()}% of the graph written)…`, plan.phases[i].name, pctOf());
        if (performance.now() - t > 30) { await politeYield(); t = performance.now(); }
      }
      state.done[i] = true;
      readyMsg(plan.phases[i].name);
      wake();
      await yieldNow();
    }
    let t = performance.now();
    for (const s of dec) {
      s.fn(db);
      state.loaded += s.n;
      progress(`Live: every day. Loading the weather hours, TailChain's decisions and the agents' judgments (${pctOf()}% of the graph written)…`, 'decisions', pctOf());
      if (performance.now() - t > 30) { await politeYield(); t = performance.now(); }
    }
    engine.run(db, engine.META_COMPLETE);
    state.full = true;
    readyMsg('decisions');
    wake();
  } catch (err) {
    state.failed = `The rest of the graph did not load (${err.message}); reload the page to try again.`;
    for (const w of waiters) w.reject(new Error(state.failed));
    waiters = [];
    throw err;
  }
}

// ---- [opfs] the graph kept in browser storage (08 §3, §5) -------------------------------------------------------------
// One store per loader and demo version, `opfs://tailchain-demo-<STORE_VERSION>-<12 hex>`. A first visit loads in memory
// (phased, above) and, once the whole graph is in, a build worker writes the store from the same downloaded bytes and
// writes the completion marker last; a return visit (or another tab) opens it read-only and is live at once.
const LOAD_WAIT_MS = 90000;   // a tab that finds the store locked by another tab's build waits, then shares it
async function openFromStorage(version) {
  const t0 = performance.now();
  state.t0 = t0;
  if (!opfs.opfsAvailable()) return false;
  const key = engine.storeKey({ version });
  const name = opfs.demoStoreName(key);
  if (!(await opfs.storeExists(name))) return false;
  progress('Opening the graph kept in this browser from your last visit (no download)…', 'stored', 0, true);
  let db;
  try {
    db = await opfs.openOpfs(RelateDb, name, true, 1000);
  } catch (err) {
    if (!opfs.isLocked(err)) { await opfs.removeStore(name); return false; }   // damaged: delete it, build it again once
    progress('Another TailChain tab is writing the graph into this browser\'s storage; this tab waits and then shares it…', 'stored', 0, true);
    try { db = await opfs.openOpfs(RelateDb, name, true, LOAD_WAIT_MS); } catch { return false; }
  }
  let marker = null;
  try { marker = opfs.hasDemo(db, key) ? opfs.readMarker(db) : null; } catch { /* an empty or damaged store */ }
  if (!marker) { try { db.free(); } catch { /* gone */ } return false; }   // half-built or another version: rebuild
  const dates = [...(marker.dates ?? [])].sort();
  state.db = db;
  state.mode = 'opfs';
  state.readOnly = true;
  state.full = true;
  state.done = [true];
  state.kept = { kept: true, reused: true };
  state.info = { legs: marker.legs, dates, meta: { version: opfs.demoVersionOf(marker.version), dates }, store: name };
  const ms = Math.round(performance.now() - t0);
  state.marks = { opened: ms };
  post({ type: 'ready', phase: 'hero', core: true, full: true, reused: true, store: 'opfs', kept: true, readOnly: true,
    phases: [{ name: 'stored', label: 'every day', legs: marker.legs, done: true }], loaded: marker.legs, total: marker.legs,
    legs: marker.legs, dates, meta: state.info.meta, ms, marks: state.marks });
  wake();
  return true;
}

// After the whole graph is live in memory: write it to OPFS in a build worker (this tab keeps answering meanwhile).
async function persist() {
  const key = engine.storeKey(state.demo.meta ?? {});
  const t0 = performance.now();
  const done = (kept, message, extra = {}) => {
    state.kept = { kept, message: message ?? null };
    post({ type: 'kept', kept, message: message ?? null, ms: Math.round(performance.now() - t0), ...extra });
  };
  if (!opfs.opfsAvailable()) return done(false, opfs.keptMessage('no-opfs'));
  if (!state.ledger) return done(false, 'The agents’ judgments did not download, so this graph is not kept in this browser; the next visit loads it again.');
  const name = opfs.demoStoreName(key);
  // already kept under the downloaded demo's own key (a first.json of another version sent the wrong key): no rebuild
  if (await opfs.storeExists(name)) {
    try {
      const db = await opfs.openOpfs(RelateDb, name, true, 0);
      const ok = opfs.hasDemo(db, key);
      db.free();
      if (ok) return done(true, null, { store: name, buildMs: 0 });
    } catch { /* locked or damaged: build it */ }
  }
  post({ type: 'kept', kept: null, message: null });
  // the page starts the build worker (opfs-store.mjs runBuild): a worker started from a worker does not start everywhere
  const r = await new Promise((resolve) => {
    buildReply = resolve;
    post({ type: 'buildreq', blob: state.raw, ledger: state.ledger, key, name });
  });
  if (r.type === 'built') {
    state.raw = null;
    opfs.pruneDemoStores(name).catch(() => {});
    return done(true, null, { store: name, buildMs: r.ms });
  }
  if (!r.locked) await opfs.removeStore(name);   // a half-written store is never left behind
  return done(false, r.message);
}

let buildReply = null;   // persist()'s wait for the page's `buildres`

// The build worker (this same file, started by the page when persist asks): one-shot load into a writable OPFS store,
// marker last.
async function build(m) {
  const t0 = performance.now();
  let db = null;
  try {
    await libs;
    await init({ module_or_path: new URL('./vendor/relate-wasm/relate_bg.wasm', import.meta.url) });
    db = await opfs.openOpfs(RelateDb, m.name, false, 3000);
    db.reset();                                    // drop a half-built or older copy
    const demo = await decodeDemo(m.blob);
    if (engine.storeKey(demo.meta ?? {}) !== m.key) throw new Error('the downloaded graph changed version while it was being kept');
    if (!m.ledger?.judgments?.length) throw new Error('the agents’ judgments were not handed to the build');
    engine.loadDemo(db, demo, m.ledger);           // one transaction (it checks every Judgment loaded), then the marker
    if (!opfs.hasDemo(db, m.key)) throw new Error('the completion marker did not read back');
    db.free();
    db = null;
    post({ type: 'built', ms: Math.round(performance.now() - t0) });
  } catch (err) {
    try { db?.free(); } catch { /* trapped */ }
    post({ type: 'buildfailed', locked: opfs?.isLocked(err) ?? false, message: opfs ? opfs.keptMessage(err) : String(err?.message ?? err) });
  }
}

// ---- messages ------------------------------------------------------------------------------------------------------
function fail(err) {
  if (isWasmTrap(err) || /recursive use of an object/.test(err?.message ?? '')) {
    if (!state.dead) {
      state.dead = 'The Relate engine in this page stopped (a WASM trap) and cannot answer any more; reload the page.';
      post({ type: 'dead', message: state.dead });
    }
    return state.dead;
  }
  return err?.message ?? String(err);
}

const median = (xs) => { const s = [...xs].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; };

const handlers = {
  async open(m) {
    if (!state.opened) {
      state.opened = (async () => {
        await init({ module_or_path: new URL('./vendor/relate-wasm/relate_bg.wasm', import.meta.url) });
        // [opfs] a return visit (or a second tab) opens the stored graph read-only: no download
        if (m.persist && m.version && (await openFromStorage(m.version))) return;
        load(m.dataUrl ?? 'data/demo.json').then(() => {
          if (m.persist) persist().catch((err) => post({ type: 'kept', kept: false, message: opfs.keptMessage(err) }));
        }).catch((err) => {
          const message = fail(err);
          state.failed ??= message;
          for (const w of waiters) w.reject(new Error(state.failed));
          waiters = [];
          post({ type: 'loadfailed', message });
        });
      })();
    }
    // answer `open` as soon as phase 0 is live
    await new Promise((resolve, reject) => {
      const tick = () => (state.done[0] ? resolve() : state.failed ? reject(new Error(state.failed)) : setTimeout(tick, 30));
      tick();
    });
    if (state.info) return { mode: state.mode, readOnly: state.readOnly, reused: true, ...state.info, ready: true };
    return { mode: 'memory', readOnly: false, legs: state.plan.rows.length, dates: state.demo.meta?.dates ?? [], meta: state.demo.meta, ready: true };
  },
  async query(m) {
    const text = await textOf(m.name);
    const waited = await waitFor(m.name, m.params);
    const r = engine.query(state.db, text, m.params);
    return { rows: r.rows, columns: r.columns, ms: r.ms, waited: Math.round(waited) };
  },
  async profile(m) {
    const text = await textOf(m.name);
    const waited = await waitFor(m.name, m.params);
    const p = cypher.profileText(text);
    const runs = [];
    let env;
    for (let i = 0; i < (m.runs ?? 5); i++) {
      env = JSON.parse(state.db.execute(p, JSON.stringify(m.params ?? {})));
      if (env.error) throw new Error(env.error);
      runs.push(env.elapsed_ms);
    }
    return { ms: median(runs), runs, waited: Math.round(waited), plan: cypher.planLines(env.plan), rows: (env.rows ?? []).length };
  },
  async text(m) {
    return { text: await textOf(m.name) };
  },
  async classify(m) {
    await waitFor('airports', {});
    return cypher.classify(state.db, m.text);
  },
  async cypher(m) {
    const waited = await waitFor(null, null);
    state.db.setStatementTimeout(15000);
    try {
      const r = cypher.runReadOnly(state.db, m.text);
      return { result: r, readOnly: false, waited: Math.round(waited) };
    } finally {
      state.db.setStatementTimeout(0);
    }
  },
};

self.onmessage = async (ev) => {
  const m = ev.data;
  if (m?.type === 'buildres') { buildReply?.(m.result); buildReply = null; return; }   // [opfs] the page's build worker is done
  lastMsg = performance.now();
  inflight++;
  try { await onMessage(m); } finally { inflight--; lastMsg = performance.now(); }
};

async function onMessage(m) {
  if (m.type === 'build') return build(m);   // [opfs] this worker is a build worker
  try {
    await libs;
  } catch (err) {
    post({ id: m.id, error: `This page's code did not load in the worker (${err.message}); reload the page.` });
    return;
  }
  if (state.dead) { post({ id: m.id, error: state.dead }); return; }
  try {
    const h = handlers[m.type];
    if (!h) throw new Error(`unknown message ${m.type}`);
    if (m.type !== 'open' && !state.opened) throw new Error('The store is not open yet.');
    if (m.type !== 'open') await state.opened;
    const out = await h(m);
    post({ id: m.id, ok: true, ...out });
  } catch (err) {
    post({ id: m.id, error: fail(err) });
  }
}
