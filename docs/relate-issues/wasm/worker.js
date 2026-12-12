// Repro worker: Relate 1.6.0 WASM on OPFS, with FileSystemSyncAccessHandle.write() returning 2^32-8 once.
import init, { RelateDb } from './relate.js';
import { isWasmTrap } from './trap.js';
import { guardSyncWrites } from './opfs-store.mjs';

const BOGUS = 4294967288; // 2^32 - 8, what Chromium 136 headless returned
const log = (...a) => { const s = a.join(' '); console.log(s); self.postMessage({ log: s }); };

self.onmessage = async ({ data: { guard, plus1 } }) => {
  const proto = FileSystemSyncAccessHandle.prototype;
  const realWrite = proto.write;
  let armed = false, writes = 0, fired = false;
  // Simulate the out-of-contract browser: after arming, the first write() writes the bytes but reports 2^32 - 8
  // (or byteLength + 1 with ?plus1=1).
  proto.write = function (buf, opts) {
    const n = realWrite.call(this, buf, opts);
    writes++;
    if (armed && !fired) { fired = true; const r = plus1 ? buf.byteLength + 1 : BOGUS; log(`[shim] write #${writes} of ${buf.byteLength} bytes at ${opts?.at}: real=${n}, returning ${r}`); return r; }
    return n;
  };
  if (guard) guardSyncWrites(proto); // the repo's guard, wrapped over the faulty write as in web/worker.js
  log(`mode=${guard ? 'GUARDED' : 'UNGUARDED'}`);

  await init();
  const name = `repro-${guard ? 'g' : 'u'}-${Date.now()}`;
  const db = await RelateDb.open(`opfs://${name}`, false);
  log(`opened opfs://${name} (writes during open: ${writes})`);

  const call = (label, fn) => {
    try { const r = fn(); log(`${label} -> OK ${r === undefined ? '' : String(r).slice(0, 200)}`); return true; }
    catch (e) { log(`${label} -> THREW ${e?.name}: ${e?.message} | isWasmTrap=${isWasmTrap(e)}`); return false; }
  };
  call('autocommit CREATE (:N {i:0})', () => db.execute('CREATE (:N {i: 0}) RETURN 1 AS ok', null));
  armed = true; log('[shim] armed');
  call('begin', () => db.begin());
  for (let i = 1; i <= 5; i++) call(`CREATE (:N {i:${i}})`, () => db.execute(`CREATE (:N {i: ${i}})`, null));
  call('commit', () => db.commit());
  log(`[shim] fired=${fired}`);
  call('MATCH count after', () => db.execute('MATCH (n:N) RETURN count(n) AS c', null));
  call('autocommit CREATE (:N {i:99})', () => db.execute('CREATE (:N {i: 99}) RETURN 1 AS ok', null));
  call('MATCH count again', () => db.execute('MATCH (n:N) RETURN count(n) AS c', null));
  // Close and reopen the same store, as the engine's message asks.
  call('db.free()', () => db.free());
  try {
    const db2 = await RelateDb.open(`opfs://${name}`, false);
    log('reopen -> OK');
    call('MATCH count after reopen', () => db2.execute('MATCH (n:N) RETURN n.i AS i ORDER BY i', null));
  } catch (e) { log(`reopen -> THREW ${e?.name}: ${e?.message} | isWasmTrap=${isWasmTrap(e)}`); }
  self.postMessage({ done: true });
};
