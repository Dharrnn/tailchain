// The browser-storage helpers (web/lib/opfs-store.mjs, spec 08 §5, pitfalls 14 §8): the store's name for the real demo
// version, the completion marker, the write() guard and what the page says when the graph is not kept.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import init, { RelateDb } from '../../web/vendor/relate-wasm/relate.js';
import { STORE_VERSION, storeKey, META_CREATE, META_COMPLETE, run } from '../../web/lib/engine.mjs';
import { demoStoreName, hasDemo, readMarker, demoVersionOf, guardSyncWrites, keptMessage, isLocked, DEMO_PREFIX, runBuild } from '../../web/lib/opfs-store.mjs';

const root = new URL('../../', import.meta.url);
const first = JSON.parse(fs.readFileSync(new URL('web/data/first.json', root), 'utf8'));

test('the demo store name is a valid Relate store name and changes with the loader and the demo', () => {
  const key = storeKey({ version: first.demo_version });
  const name = demoStoreName(key);
  assert.match(name, /^[A-Za-z0-9_-]{1,64}$/);
  assert.ok(name.startsWith(`${DEMO_PREFIX}${STORE_VERSION}-`));
  assert.equal(name, `tailchain-demo-${STORE_VERSION}-${first.demo_version.slice(0, 12)}`);
  assert.notEqual(demoStoreName(`${STORE_VERSION + 1}:${first.demo_version}`), name);
  assert.notEqual(demoStoreName(`${STORE_VERSION}:ffff${first.demo_version}`), name);
  assert.equal(demoVersionOf(key), first.demo_version);
});

test('the completion marker: only a complete store of this key counts', async () => {
  await init({ module_or_path: fs.readFileSync(new URL('web/vendor/relate-wasm/relate_bg.wasm', root)) });
  const key = storeKey({ version: first.demo_version });
  const db = new RelateDb();
  assert.equal(hasDemo(db, key), false);                     // empty
  run(db, META_CREATE, { version: key, dates: ['2026-09-19'], legs: 3 });
  assert.equal(hasDemo(db, key), false);                     // half-built: complete is false
  run(db, META_COMPLETE);
  assert.equal(hasDemo(db, key), true);
  assert.equal(readMarker(db).legs, 3);
  assert.equal(hasDemo(db, `${STORE_VERSION - 1}:${first.demo_version}`), false);   // another loader version: rebuild
  run(db, META_CREATE, { version: key, dates: [], legs: 0 });
  assert.equal(hasDemo(db, key), false);                     // two markers: not trusted
});

test('the write() guard turns an impossible byte count into a QuotaExceededError', () => {
  const proto = { write(buf) { return buf.byteLength === 4 ? 4294967288 : buf.byteLength; } };
  guardSyncWrites(proto);
  guardSyncWrites(proto);                                    // installing twice wraps once
  assert.equal(proto.write(new Uint8Array(8)), 8);
  assert.throws(() => proto.write(new Uint8Array(4)), (e) => e.name === 'QuotaExceededError' && /4294967288 for 4 bytes/.test(e.message));
});

test('what the page says when the graph is not kept', () => {
  assert.match(keptMessage(new DOMException('x', 'QuotaExceededError')), /storage refused the graph \(full, or a private window\)/);
  assert.match(keptMessage(new Error('Browser storage refused a write (write() returned 4294967288 for 8 bytes)')), /refused the graph/);
  assert.match(keptMessage(new Error('storage locked: opfs://tailchain-demo-6-x')), /Another TailChain tab/);
  assert.match(keptMessage(new Error('boom')), /could not be kept in browser storage \(boom\); this tab keeps it in memory/);
  assert.ok(isLocked(new Error('storage locked: opfs://a')));
  assert.ok(!isLocked(new Error('other')));
});

// A worker that starts a worker does not start in every browser (the Claude desktop pane on http://127.0.0.1 never
// fetches it), so the page starts the build worker and relays the result (runBuild).
class FakeWorker {
  constructor(reply) { this.reply = reply; this.sent = []; this.terminated = false; }
  postMessage(m) { this.sent.push(m); queueMicrotask(() => this.reply(this, m)); }
  terminate() { this.terminated = true; }
}
test('runBuild: the page starts the build worker, relays built or buildfailed, and always terminates it', async () => {
  const blob = new Blob(['{}']);
  let w;
  const ledger = { judgments: [{ id: 'j' }] };   // the agents' Judgments go to the build with the bytes: it never re-fetches them
  const ok = await runBuild(() => (w = new FakeWorker((me) => me.onmessage({ data: { type: 'built', ms: 12 } }))), { blob, ledger, key: 'k', name: 'n' });
  assert.deepEqual(ok, { type: 'built', ms: 12 });
  assert.deepEqual(w.sent, [{ type: 'build', blob, ledger, key: 'k', name: 'n' }]);
  assert.equal(w.terminated, true);
  const dead = await runBuild(() => (w = new FakeWorker((me) => me.onerror({ message: '' }))), { blob, key: 'k', name: 'n' });
  assert.equal(dead.type, 'buildfailed');
  assert.match(dead.message, /the build worker did not start/);
  assert.equal(w.terminated, true);
  const threw = await runBuild(() => { throw new Error('no workers here'); }, { blob, key: 'k', name: 'n' });
  assert.match(threw.message, /no workers here/);
});

test('no worker starts a worker, and the worker names the page\'s own queries (no 404 probes)', () => {
  const worker = fs.readFileSync(new URL('web/worker.js', root), 'utf8');
  const app = fs.readFileSync(new URL('web/app.js', root), 'utf8');
  assert.doesNotMatch(worker, /new Worker\(/);
  assert.match(worker, /type: 'buildreq'/);
  assert.match(app, /m\.type === 'buildreq'/);
  const listed = [...worker.match(/const WEB_QUERIES = new Set\(\[([^\]]*)\]\)/)[1].matchAll(/'([a-z_0-9]+)'/g)].map((x) => x[1]).sort();
  const files = fs.readdirSync(new URL('web/queries/', root)).filter((f) => f.endsWith('.cypher')).map((f) => f.slice(0, -7)).sort();
  assert.deepEqual(listed, files);
  const shared = fs.readdirSync(new URL('queries/', root)).filter((f) => f.endsWith('.cypher')).map((f) => f.slice(0, -7));
  assert.deepEqual(files.filter((f) => shared.includes(f)), []);   // no name in both folders
});
