# Relate 1.6.0 bug repros

<!-- Type: Reference -->

- **Status:** Live. Not filed upstream.
- **Last reviewed:** 2026-12-12
- **Owner:** Dharrnn

Each folder holds the scripts, the exact output and a verdict. Run them from the repository root after
`./judge.sh` (it installs Relate 1.6.0 into `.venv/`) and `scripts/get-relate-cli.sh` (the CLI in `tools/relate`).
Scratch stores go to the system temp folder; no script opens `bundles/` in place.

| Folder | Item | Verdict |
|---|---|---|
| [`cli/`](cli/) | `relate extension check .` panics, exit 101 | Bug, reproduces |
| [`cli/`](cli/) | writable open + close rewrites a 1.6.0 store | Does not reproduce |
| [`cli/`](cli/) | two processes create one store at once | Does not reproduce ("storage locked") |
| [`cli/`](cli/) | `relate import`: empty CSV, type inference, point columns | Documented behaviour; points are a feature gap |
| [`perf/`](perf/) | the planner ignores the import's RANGE index | Bug, reproduces |
| [`perf/`](perf/) | read-only open time grows with store size | Linear load cost, not a bug |
| [`wasm/`](wasm/) | an over-reported OPFS `write()` count panics and kills the instance | Bug, reproduces |
