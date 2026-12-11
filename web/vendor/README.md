<!-- Type: Reference -->
# Vendored third-party code

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** tailchain maintainers

## relate-wasm

| Field | Value |
|---|---|
| Package | `@relate/relate-wasm` 1.6.0 |
| Source | `relate-relate-wasm-1.6.0.tgz` from the Relate release `v1.6.0` (<https://github.com/relatedb/relate/releases/download/v1.6.0/relate-relate-wasm-1.6.0.tgz>) |
| Tarball SHA-256 | `f1b1f5c012ba84a78f1dd0e19900f4112ce271c1a9e24d4b3c427afb593bf65d` (3,488,943 bytes), listed in the signed `vendor/assets.json` |
| `relate_bg.wasm` SHA-256 | `6f8fbec6a0d2cbd472ca7d035263055931bed21b054c5f26ba77e65c8048e23f` |
| Licence | Apache-2.0 |
| Modification | none: every file below is byte-identical to the tarball's |

Vendored files in `web/vendor/relate-wasm/`: `relate.js`, `relate_bg.wasm`, `opfs.js`, `trap.js`, `envelope.js`,
`snippets/relate-wasm-790feba5c64d2149/js/opfs.js` (imported by `relate.js`) and `package.json` (its
`"type": "module"` is needed by Node). The `.d.ts` files and the package README are left out.

The tarball ships no licence file. `LICENSE` is the Apache-2.0 text copied byte for byte from the hash-checked
`relate_db-1.6.0` wheel (`relate_db-1.6.0.dist-info/licenses/LICENSE`, SHA-256
`64bba3e697b863171013eb3d942a67615d6c9383c4fcf0fc4abb994040e71dc4`). The release's `THIRDPARTY-NOTICES.md`
(SHA-256 `18e62e9db55d2e251d2953b9c603ad25b54fad9d800a139cfa78d47c09358bfd`) is not vendored.

## Rebuild the vendored files

```bash
curl -fsSL -o relate-relate-wasm-1.6.0.tgz \
  https://github.com/relatedb/relate/releases/download/v1.6.0/relate-relate-wasm-1.6.0.tgz
echo "f1b1f5c012ba84a78f1dd0e19900f4112ce271c1a9e24d4b3c427afb593bf65d  relate-relate-wasm-1.6.0.tgz" | shasum -a 256 -c -
mkdir -p unpacked && tar -xzf relate-relate-wasm-1.6.0.tgz -C unpacked
cmp unpacked/package/relate_bg.wasm web/vendor/relate-wasm/relate_bg.wasm
```

## API notes

- `import init, { RelateDb } from './vendor/relate-wasm/relate.js'`. Call `await init()` in the browser and
  `await init({ module_or_path: bytes })` in Node.
- `new RelateDb()` is in-memory and writable. `RelateDb.open('opfs://<name>', readOnly)` is durable and works only in
  a dedicated worker (`<name>` is 1-64 characters of `[A-Za-z0-9_-]`).
- `db.execute(text, paramsJson | null, { readOnly: true }?)` returns a JSON string envelope
  `{columns, rows, stats, error, elapsed_ms, plan, notifications}`. Engine errors arrive in `error`; they do not throw.
- Relate 1.6.0 cannot open a `.rl` file from bytes, and WASM cannot write one.
- After a WASM trap (`isWasmTrap` in `trap.js`) the instance is dead: create a new one.
