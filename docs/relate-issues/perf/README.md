# Relate 1.6.0 performance repros (A and B)

- **Status:** Draft, not filed
- **Last reviewed:** 2026-12-12
- **Env:** relate 1.6.0 (CLI and Python), Darwin Dharans-MacBook-Pro.local 25.6.0 Darwin Kernel Version 25.6.0: Fri Jul 31 19:16:20 PDT 2026; root:xnu-12377.161.14~5/RELEASE_ARM64_T8142 arm64, Apple M5. Load average 3-5 during runs, so compare db hits, not time.
- Data is synthetic: `gen.py N prefix` writes `Leg {leg_id:ID(Leg), tail, dep}` nodes chained by `NEXT` (400k nodes, 390k relationships).
- Run: `.venv/bin/python docs/relate-issues/perf/repro_a_farend_index.py 400000` and `repro_b_readonly_open.py`. Stores go to $TMPDIR/relate-repro/perf/.

## A. Import range index not used by the planner: REPRODUCES (and is wider than reported)

`import_Leg_leg_id` (RANGE) exists in the plain store, but the planner does not use it. Plain `relate import` vs `import --graph-type`, 400k nodes, target leg_id=300001:

| Query | Plain store: db hits, plan | --graph-type: db hits, plan |
|---|---|---|
| far end `(a)-[:NEXT]->(b {leg_id:$id})` | 790,000; Expand only (400,000 nodes walked), 278 ms | 2; NodeIndexSeek, 0.10 ms |
| far end `(a)-[:NEXT*1..3]->(b {leg_id:$id})` | 2,680,000; Expand only, 1,062 ms | 3; NodeIndexSeek, 0.09 ms |
| near end `(a {leg_id:$id})-[:NEXT]->(b)` | 790,000; Expand only, 281 ms | 2; NodeIndexSeek, 0.11 ms |
| `MATCH (b {leg_id:$id}) MATCH (a)-[:NEXT]->(b)` | 3 (see note); NodeByLabelScan, 33 ms | 3; NodeIndexSeek, 0.11 ms |

- The gap is not specific to the far end: the near-end id also scans on the plain store.
- The planner warns "estimated rows 10x or more above the actual rows" (estimate 400,000, actual 1).
- The "anchored in its own MATCH" workaround is not index-backed on the plain store. It uses NodeByLabelScan, whose db hits (3) are under-reported against its 33 ms. Treat db hits as unreliable for that operator. It is still about 8x faster than the single-pattern form.
- The original numbers (279 ms, 1,112,133 hits at ~500k nodes) match this run's 278 ms and 790,000 hits at 400k.

## B. Read-only open time grows with size: REPRODUCES as linear cost, not a bug

Median of 3 `relate.connect(path, read_only=True)` runs (a trivial query afterwards takes 0.2 ms):

| Nodes (+ rels) | Store size | Open median | Per 1k nodes |
|---|---|---|---|
| 50k (+49k) | 1.4 MB | 0.078 s | 1.56 ms |
| 200k (+195k) | 5.6 MB | 0.321 s | 1.60 ms |
| 400k (+390k) | 11.1 MB | 0.668 s | 1.67 ms |

Linear and tight across runs (<5% spread). Open is O(store), not O(1): it loads or rebuilds the whole graph, at about 16 MB/s of store, which is slower than a plain file read. After open, queries are instant. So it is expected load cost, but a read-only open is not a cheap per-lookup operation. Absolute times were faster than the original (0.84 s at 200k, 2.34 s at 400k), which may reflect different data shape or machine. I did not profile what open does internally.
