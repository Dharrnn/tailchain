// Your trips' worker (spec 08 §9, 11 §3): the private Relate store `opfs://tailchain-trips`, created by the first
// flight added (a visit that adds none loads no WASM here), or an in-memory store when the browser has no OPFS.
// Relate gives a store one writer, so this worker runs one message at a time, each write one transaction to its commit.
// Nothing in this store is sent anywhere: the only requests are the static query files and the Relate WASM.
// No static ./lib/ imports: the modules are revalidated, then imported dynamically (a stale cached module once killed
// the public worker).
import init, { RelateDb } from './vendor/relate-wasm/relate.js';

const LIBS = ['./lib/opfs-store.mjs', './lib/tripstore.mjs', './lib/claim.mjs'];
let opfs, ts, claim;
const libs = Promise.all(LIBS.map((u) => fetch(new URL(u, import.meta.url), { cache: 'no-cache' }).catch(() => {})))
  .then(() => Promise.all(LIBS.map((u) => import(u))))
  .then(([o, t, c]) => {
    opfs = o; ts = t; claim = c;
    opfs.guardSyncWrites(self.FileSystemSyncAccessHandle?.prototype);   // 14 §8: before the store opens
  });

const state = { db: null, storage: 'none yet', note: null, wasm: null, texts: null, last: null };
const LOCKED = 'Your trips are open in another tab of this browser: one writer per store. Close it, then reload.';

async function texts() {
  if (state.texts) return state.texts;
  const get = async (path) => {
    const r = await fetch(new URL(path, import.meta.url), { cache: 'no-cache' });
    if (!r.ok) throw new Error(`could not read ${path} (HTTP ${r.status})`);
    return r.text();
  };
  const t = Object.fromEntries(await Promise.all(ts.STATEMENTS.map(async (n) => [n, await get(`../queries/${n}.cypher`)])));
  const files = await Promise.all(ts.DECISION_FILES.map(async (file) => ({ file, text: await get(`../${file}`) })));
  const bytes = new TextEncoder().encode(files.map((f) => f.text).join(''));
  state.texts = { ...t, queries: await Promise.all(files.map(async (f) => ({ ...f, sha256: await claim.sha256Hex(f.text) }))),
    queryHash: await claim.sha256Hex(bytes) };
  return state.texts;
}

// Open the store; `create` only for a write (the first flight added creates it).
async function store(create) {
  if (state.db) return state.db;
  const exists = opfs.opfsAvailable() && (await opfs.storeExists(opfs.TRIPS_STORE));
  if (!create && !exists) return null;
  state.wasm ??= init({ module_or_path: new URL('./vendor/relate-wasm/relate_bg.wasm', import.meta.url) });
  await state.wasm;
  if (opfs.opfsAvailable()) {
    try {
      state.db = await opfs.openOpfs(RelateDb, opfs.TRIPS_STORE, false, 3000, 200);
      state.storage = 'opfs';
      return state.db;
    } catch (err) {
      if (opfs.isLocked(err)) throw new Error(LOCKED);
      state.note = `This browser's storage did not open your trips (${err.message}), so they stay in this tab only and are gone when you close it.`;
    }
  } else {
    state.note = 'This browser gives the page no private file storage (OPFS), so your trips stay in this tab only and are gone when you close it.';
  }
  state.db = new RelateDb();
  state.storage = 'memory';
  return state.db;
}

const meta = () => ({ storage: state.storage, note: state.note });
const ops = {
  async trips() {
    const db = await store(false);
    if (!db) return { trips: [], commits: 0, ...meta() };
    return { ...ts.listTrips(db), ...meta() };
  },
  async add(m) {
    const t = await texts();
    const db = await store(true);
    const r = ts.addFlight(db, t, { trip: m.trip, name: m.name, leg: m.leg, params: { ...m.params, query_hash: t.queryHash } });
    if (!r.already) state.last = r.undo;
    return { ...r, ...meta() };
  },
  async undo() {
    const db = await store(false);
    if (!db) throw new Error('Nothing to undo.');
    const r = ts.undoLast(db, state.last);
    state.last = null;
    return { ...r, ...meta() };
  },
  async export(m) {
    const t = await texts();
    const db = await store(false);
    if (!db) throw new Error('Add a flight first.');
    const dump = ts.exportDump(db, t, { trip: m.trip, queries: t.queries });
    const sel = claim.selectFlight(dump, m.trip, m.decision_id);
    if (!sel) throw new Error(`No Decision ${m.decision_id} in this trip.`);
    const c = claim.claimJson(sel, { exportedAt: new Date().toISOString() });
    const json = `${JSON.stringify(c, null, 2)}\n`;
    const name = claim.claimName(c);
    const sha256 = await claim.sha256Hex(json);
    return { name, json, sha256, html: claim.summaryHtml(c, { name, sha256 }), counts: c.counts, ms: dump.ms };
  },
  // "Clear all my data": free the store, then delete relate/tailchain-trips; say whether it is gone.
  async clear() {
    try { state.db?.free(); } catch { /* trapped: the directory goes anyway */ }
    state.db = null;
    state.last = null;
    const gone = await opfs.removeStore(opfs.TRIPS_STORE);
    state.storage = 'none yet';
    state.note = null;
    return { gone: gone && !(await opfs.storeExists(opfs.TRIPS_STORE)), ...meta() };
  },
};

// One message at a time, each to its end, so two callers' writes serialise.
let chain = Promise.resolve();
self.onmessage = (ev) => {
  const m = ev.data;
  chain = chain.then(async () => {
    try {
      await libs;
    } catch (err) {
      self.postMessage({ id: m.id, error: `This page's code did not load in the trips worker (${err.message}); reload the page.` });
      return;
    }
    try {
      const op = ops[m.op];
      if (!op) throw new Error(`unknown op ${m.op}`);
      self.postMessage({ id: m.id, ok: true, ...(await op(m)) });
    } catch (err) {
      self.postMessage({ id: m.id, error: err?.message ?? String(err) });
    }
  });
};
