// Keeping a Relate store in the browser's Origin Private File System (spec 08 §5, pitfalls 14 §8 and §15): the
// store's name, the completion marker, read-only sharing between tabs, the write() guard, and what to say when the
// browser refuses. Used by the public worker (worker.js), its build worker (started by the page) and the trips worker.
// The OPFS calls run only in a dedicated worker; the naming, marker and message helpers are pure and tested in Node.

// Relate's OPFS glue keeps each store in `relate/<name>/`; a name is 1-64 characters of [A-Za-z0-9_-].
export const OPFS_DIR = 'relate';
export const DEMO_PREFIX = 'tailchain-demo-';
export const TRIPS_STORE = 'tailchain-trips';
const NAME_OK = /^[A-Za-z0-9_-]{1,64}$/;

// One store per loader version and demo version: `tailchain-demo-<STORE_VERSION>-<first 12 hex of the demo version>`.
// The full key (`<STORE_VERSION>:<demo version>`) is checked against the Meta node on open, so a truncated-name
// collision still rebuilds.
export function demoStoreName(key) {
  const [loader, ...rest] = String(key).split(':');
  const ver = rest.join(':').replace(/[^A-Za-z0-9]/g, '').slice(0, 12);
  const name = `${DEMO_PREFIX}${String(loader).replace(/[^0-9]/g, '')}-${ver}`;
  if (!NAME_OK.test(name)) throw new Error(`not a valid store name: ${name}`);
  return name;
}

// The marker the build writes last, in its own transaction (engine.META_CREATE then META_COMPLETE): exactly one
// (:Meta {key: 'demo'}) with complete: true and this key. Returns the marker's fields, or null (rebuild).
export const META_READ = "MATCH (m:Meta {key: 'demo'}) RETURN m.version AS version, m.complete AS complete, m.dates AS dates, m.legs AS legs, m.labels AS labels";
export function readMarker(db) {
  const env = JSON.parse(db.execute(META_READ, null));
  if (env.error) return null;
  const rows = env.rows ?? [];
  return rows.length === 1 ? rows[0] : null;
}
export function hasDemo(db, key) {
  const m = readMarker(db);
  return Boolean(m && m.complete === true && m.version === key && m.labels === 'all');
}
// The demo's own version, from the stored key ("6:870c…" -> "870c…").
export const demoVersionOf = (key) => String(key ?? '').split(':').slice(1).join(':');

// Chromium can return 2^32 - 8 from FileSystemSyncAccessHandle.write() when a write cannot complete; Relate 1.6 takes
// it as a byte count and traps (opfs/slot.rs:138), killing the instance. Throw a QuotaExceededError instead, so the
// commit fails as a storage error and the page keeps its in-memory graph. Install before any store is opened.
export function guardSyncWrites(proto) {
  const write = proto?.write;
  if (!write || write.__tcGuarded) return;
  const guarded = function (buf, opts) {
    const n = write.call(this, buf, opts);
    if (!(n <= buf.byteLength)) {
      throw new DOMException(`Browser storage refused a write (write() returned ${n} for ${buf.byteLength} bytes): quota or memory exhausted`, 'QuotaExceededError');
    }
    return n;
  };
  guarded.__tcGuarded = true;
  proto.write = guarded;
}

// The vendored glue always asks for an exclusive sync handle; while a store opens read-only, ask for a read-only one
// (Chrome 121+), so tabs share the stored graph. A browser without the mode ignores it and gets an exclusive handle.
let shared = false;
export function patchReadOnlyHandles(fshProto) {
  const create = fshProto?.createSyncAccessHandle;
  if (!create || create.__tcPatched) return;
  const patched = function (opts) { return create.call(this, shared ? { mode: 'read-only' } : opts); };
  patched.__tcPatched = true;
  fshProto.createSyncAccessHandle = patched;
}

export const isLocked = (err) => /storage locked|ambiguous legacy storage role/.test(String(err?.message ?? err));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// RelateDb.open, retried while another tab holds the store (one writer per store), for up to `waitMs`.
export async function openOpfs(RelateDb, name, readOnly, waitMs = 3000, stepMs = 250) {
  for (const t0 = Date.now(); ;) {
    shared = readOnly;
    try {
      return await RelateDb.open(`opfs://${name}`, readOnly);
    } catch (err) {
      if (!isLocked(err) || Date.now() - t0 >= waitMs) throw err;
    } finally {
      shared = false;
    }
    await sleep(stepMs);
  }
}

export const opfsAvailable = () => typeof navigator !== 'undefined' && Boolean(navigator.storage?.getDirectory);

async function relateDir(create = false) {
  const root = await navigator.storage.getDirectory();
  return root.getDirectoryHandle(OPFS_DIR, { create });
}
// Whether a store holds anything yet (its catalog file exists and is not empty), without creating it.
export async function storeExists(name) {
  if (!opfsAvailable()) return false;
  try {
    const dir = await (await relateDir()).getDirectoryHandle(name);
    const file = await (await dir.getFileHandle('catalog')).getFile();
    return file.size > 0;
  } catch {
    return false;
  }
}
// Delete `relate/<name>/` (the whole store). True when it is gone afterwards.
export async function removeStore(name) {
  if (!opfsAvailable()) return true;
  try {
    await (await relateDir()).removeEntry(name, { recursive: true });
  } catch (err) {
    if (err?.name !== 'NotFoundError') return false;
  }
  return true;
}
export async function listStores() {
  if (!opfsAvailable()) return [];
  try {
    const out = [];
    for await (const [name, h] of (await relateDir()).entries()) if (h.kind === 'directory') out.push(name);
    return out.sort();
  } catch {
    return [];
  }
}
// Old demo stores (another loader or demo version) are never read again: delete them, skipping any another tab holds.
export async function pruneDemoStores(keep) {
  const gone = [];
  for (const name of await listStores()) {
    if (name.startsWith(DEMO_PREFIX) && name !== keep && (await removeStore(name))) gone.push(name);
  }
  return gone;
}

// What the page says when the graph is not kept (spec 08 §5, "Persistence outcomes").
export const QUOTA_RE = /QuotaExceeded|quota|storage refused a write|no space|disk full|out of memory/i;
// The build worker runs beside the public worker, started by the page: the public worker asks with a `buildreq`
// message (the downloaded bytes, the ledger's Judgments, the key, the store name) and gets `runBuild`'s result back. A worker started from
// inside a worker does not start everywhere: the Chromium of the Claude desktop pane never fetches one on
// http://127.0.0.1 (an ErrorEvent with no message), and Safari before 15.5 has no nested workers at all.
export function runBuild(makeWorker, { blob, ledger = null, key, name }) {
  return new Promise((resolve) => {
    let b = null;
    const end = (r) => { try { b?.terminate(); } catch { /* gone */ } resolve(r); };   // releases its handles even after a trap
    try { b = makeWorker(); } catch (err) { end({ type: 'buildfailed', message: keptMessage(err) }); return; }
    b.onmessage = (ev) => { if (ev.data?.type === 'built' || ev.data?.type === 'buildfailed') end(ev.data); };
    b.onerror = (e) => end({ type: 'buildfailed', message: keptMessage(new Error(e?.message || 'the build worker did not start')) });
    b.postMessage({ type: 'build', blob, ledger, key, name });
  });
}

export function keptMessage(err) {
  if (isLocked(err)) return 'Another TailChain tab is writing the graph into this browser\'s storage, so this tab keeps its own copy in memory; it is not kept for the next visit.';
  if (QUOTA_RE.test(String(err?.name ?? '')) || QUOTA_RE.test(String(err?.message ?? err))) {
    return 'This browser\'s storage refused the graph (full, or a private window), so it stays in memory in this tab and is not kept for the next visit.';
  }
  if (err === 'no-opfs') return 'This browser gives the page no private file storage (OPFS), so the graph stays in memory in this tab and is not kept for the next visit.';
  return `The graph could not be kept in browser storage (${err?.message ?? String(err)}); this tab keeps it in memory.`;
}
