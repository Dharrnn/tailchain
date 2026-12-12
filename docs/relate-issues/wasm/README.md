# Relate 1.6.0 WASM: OPFS write() count over the buffer length kills the instance

<!-- Type: Reference -->

- **Status:** Reproduced, not filed
- **Last reviewed:** 2026-12-12
- **Verdict:** REPRODUCES
- **Owner:** dharan

## Summary

The trigger is a browser returning an out-of-contract value:
`FileSystemSyncAccessHandle.write()` reports more bytes than the buffer it got.
Chromium 136 headless returned 4294967288 (2^32 − 8) after a partial write near
quota (pitfalls 14 §8). The Relate issue is that the engine trusts the count,
slices with it at `opfs/slot.rs:138`, and panics. The panic becomes a wasm
`unreachable` trap, so the instance is dead: every later call fails, `free()`
fails, and a reopen in the same worker throws `storage locked` (whether ending
the worker frees the store was not tested). Any over-count does it: `byteLength + 1`
panics at the same line ("range start index 5 out of range for slice of length 4"). The same count reported
as a thrown `QuotaExceededError` (the repo's `guardSyncWrites`) surfaces as a
clean storage error, and a close and reopen recovers the store. So the two
symptoms listed in pitfalls 14 §15 are not the same bug: the panic and dead
instance is the bug; "uncertain WAL outcome … close and reopen" is what the
engine correctly does when `write()` throws, and it is recoverable.

## Versions

- Relate `@relate/relate-wasm` 1.6.0 (`web/vendor/relate-wasm/`, unmodified)
- Chromium 159.0.8154.6 headless (Playwright 1.65.1, build chromium-1255)
- macOS 26 (Darwin 25.6.0), arm64

## Repro

A dedicated module worker (`worker.js`) wraps
`FileSystemSyncAccessHandle.prototype.write` before Relate opens OPFS. The
wrapper does the real write, and once armed it returns 4294967288 for the next
write only. The worker opens `opfs://repro-…` writable, autocommits one node,
arms the shim, runs `begin`, five `CREATE`s and `commit`, then two more
statements, `free()`, and a reopen of the same store. `run.mjs` runs it three
times: without a guard; with `guardSyncWrites` from `web/lib/opfs-store.mjs`
wrapped over the faulty `write`, the same order as `web/worker.js`; and without
a guard with the shim returning `byteLength + 1`.

```bash
PLAYWRIGHT_NODE_MODULES=/path/to/node_modules ./repro.sh
```

`repro.sh` copies the vendored bundle and the guard into a temp dir, serves it
on a free localhost port, runs `run.mjs`, and stops the server. Full output is
in `output.txt`.

## Output without the guard

The first write of the commit (4 bytes at offset 126) reports 4294967288:

```text
[console.log] [shim] write #6 of 4 bytes at 126: real=4, returning 4294967288
[console.error] panicked at surfaces/relate-wasm/src/opfs/slot.rs:138:23:
range start index 4294967288 out of range for slice of length 4
[console.log] commit -> THREW RuntimeError: unreachable | isWasmTrap=true
[console.log] MATCH count after -> THREW Error: recursive use of an object detected which would lead to unsafe aliasing in rust | isWasmTrap=true
[console.log] autocommit CREATE (:N {i:99}) -> THREW Error: recursive use of an object detected which would lead to unsafe aliasing in rust | isWasmTrap=true
[console.log] MATCH count again -> THREW Error: recursive use of an object detected which would lead to unsafe aliasing in rust | isWasmTrap=true
[console.log] db.free() -> THREW Error: attempted to take ownership of Rust value while it was borrowed | isWasmTrap=false
[console.log] reopen -> THREW Error: storage locked: opfs://repro-u-<timestamp> | isWasmTrap=false
```

## Output with the guard

```text
[console.log] [shim] write #6 of 4 bytes at 126: real=4, returning 4294967288
[console.log] commit -> THREW Error: storage error: uncertain WAL outcome after safe LSN 1 / timestamp 1 (storage error: Browser storage refused a write (write() returned 4294967288 for 4 bytes): quota or memory exhausted); close and reopen | isWasmTrap=false
[console.log] MATCH count after -> OK {"columns":[],"rows":[],"stats":{},"error":"storage error: uncertain WAL outcome after safe LSN 1 / timestamp 1; close and reopen"}
[console.log] db.free() -> OK
[console.log] reopen -> OK
[console.log] MATCH count after reopen -> OK {"columns":["i"],"columnTypes":["INTEGER"],"rows":[{"i":0}],...}
```

The failed transaction is gone after the reopen; the autocommitted node remains.

## What Relate could do

`slotWrite` (in `snippets/…/js/opfs.js`) returns the browser's count unchecked,
and the Rust side uses it as a slice index. Rejecting a count above the
requested length (and a negative or non-integer one) as a storage error, the
same path a thrown `write()` already takes, would give the clean outcome above
without a host-side guard. A short write still passes both today and with the
guard.

## Limits

- The shim fakes the bogus count; the real Chromium 136 behaviour is from the
  repo's own logs (pitfalls 14 §8, commit 13d938a), not re-observed here.
- The slice length in the panic is the 4-byte write here; the original run
  reported 135523242, a larger write, with the same location and start index.
