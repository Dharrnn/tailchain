# Relate 1.6.0 CLI repro results

- **Status:** Live
- **Last reviewed:** 2026-12-12
- **Owner:** dharan
- **Versions:** `relate v1.6.0` (CLI, `tools/relate`), Python `relate` 1.6.0
- **OS:** Darwin 25.6.0 arm64 (macOS, `Darwin Dharans-MacBook-Pro.local`)

Scratch stores live in `$TMPDIR/relate-repro/cli/`. Run each script as `bash` or `.venv/bin/python`. Nothing was filed or committed.

| # | Item | Verdict | Script |
|---|---|---|---|
| 1 | `extension check .` panics | REPRODUCES | `1_extension_check_panic.sh` |
| 2 | Writable open + close rewrites file | DOES NOT REPRODUCE (on 1.6.0-written files) | `2_writable_open_rewrites.py` |
| 3 | Create race gives "ambiguous legacy storage role" | DOES NOT REPRODUCE (30/30 gave "storage locked") | `3_create_race.py` |
| 4a | Import refuses header-only CSV | EXPECTED BEHAVIOUR (clean exit 6) | `4_import.sh` |
| 4b | Import infers untyped column types | EXPECTED BEHAVIOUR (documented); leading zeros lost | `4_import.sh` |
| 4c | Import cannot type `point` | FEATURE GAP (documented type list) | `4_import.sh` |

## 1. extension check panic: REPRODUCES

`relate extension check .`, `./` and `..` all exit 101 with
`panicked at surfaces/relate-cli/src/extensions/registry.rs:385:10: a read_dir entry path always has a file name`.
The backtrace runs `package_name` <- `load_package` <- `check::run`. An absolute path exits 2 cleanly:
`manifest: failed: extension 'ext': no extension.json in the package directory`.
Likely cause (inference): the package name is taken from `Path::file_name()` of the argument, which is `None` for `.` and `..`.

## 2. writable open + close: DOES NOT REPRODUCE

Writable `connect()` then `close()` with nothing executed left size and sha256 unchanged for copies of `bundles/ledger-demo.rl`
(18051072 bytes, sha `cacaca01d647fb3f`), `bundles/demo.rl` (19165184 bytes, sha `7bceeee0b72f6211`), and a freshly created store
(24576 bytes). A read-only open also left them unchanged.
The reported growth (13,623,296 to 16,744,448 bytes, then a version-9 snapshot refused by 1.5.0) fits a **format upgrade on first
writable open of a file written by an older Relate**. The current bundles are already 1.6.0-written, so there is nothing to upgrade.
Untested: opening a genuine 1.5.0-written store, which this checkout does not have. Treat as expected version-upgrade behaviour unless a 1.5.0 file shows a rewrite on a second open.

## 3. create race: DOES NOT REPRODUCE

30 attempts, two processes starting together at a shared timestamp and creating the same new `.rl` path (macOS, local disk).
Every attempt: one process `OK`, the other `OperationalError: storage locked: <path>`. No "ambiguous legacy storage role" in 30 runs.
The earlier sighting may need a tighter window or a different hold time. The `time.sleep(0.2)` hold in the script makes the loser see a lock; a no-hold variant is untested.

## 4. import

- **(a) empty CSV:** header-only file exits 6: `empty.csv: no data rows found; the files hold only a header or nothing` (`validation_error`). A clear, deliberate refusal. Expected behaviour, though a feature gap if you want an empty typed label.
- **(b) inference:** untyped `zip` with values `01234`, `98765` is imported as `int`; `valueType(p.zip)` is `INTEGER NOT NULL` and `01234` is stored as `1234`. `--help` says "untyped column types are detected", so this is documented. The loss of leading zeros is the sharp edge; declare `zip:string` to avoid it.
- **(c) point:** `loc:point` exits 6: `unsupported type 'point'; use string, int, float, boolean (append [] for an array) or a :ID/...`. The `--help` type list has no point (it also lists date/datetime/vector, which this error text omits). A feature gap. A plain `loc` column of `point({...})` text imports as `string`. A minor inconsistency: the error message's type list is shorter than the `--help` list.
