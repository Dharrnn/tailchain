# TailChain quickstart for reviewers

<!-- Type: How-to -->

- **Status:** Live
- **Last reviewed:** 2026-12-12
- **Owner:** Dharrnn

TailChain traces a "late aircraft" delay back along the same plane to the flight
where it began, in one Relate 1.6.0 graph (`bundles/demo.rl`). All data is real
and public (BTS, FAA ATCSCC, IEM, 19-22 Sep 2026). Links: the
[live demo](https://dharrnn.github.io/tailchain/), the
[repository](https://github.com/Dharrnn/tailchain) and the
[1:55 video](https://youtu.be/xMwxKQWxHQ4).

## Five minutes, no install

1. Open [dharrnn.github.io/tailchain](https://dharrnn.github.io/tailchain/). It
   runs Relate WASM in your browser. The answer for OH5376 (21 Sep) appears at
   once; the whole live graph is ready in 20-30 s on a first visit.
2. Read the hero answer: OH5376 DCA→GRR, +140 min, officially "late aircraft",
   traced back 3 flights to OH5626 RDU→DCA, an air-traffic delay. An FAA ground
   stop at DCA was in force while it waited (87 of 206 minutes).
3. Click the **DL1018, 20 Sep** chip (or type it, pick the date and click
   **Look up**): the same official reason, the opposite answer (traced back 2
   flights to a carrier delay at TPA).
4. Click the **AA5376, 21 Sep** chip, the number on a codeshare ticket: it
   resolves through `MARKETED_BY` to the flight PSA Airlines operated as OH5376.
5. Click **The Cypher behind it** under an answer to see each statement and its
   PROFILE plan.
6. Open **Under the hood**: the Judgment Ledger (agents' verdicts, for example
   AA2976 on 21 Sep), the graph in this tab, and a read-only Cypher box.

## Clone and check (about 20 s)

You need macOS or Linux, Python 3.11+ and OpenSSH 8.1+.

```bash
git clone https://github.com/Dharrnn/tailchain.git && cd tailchain && ./judge.sh
```

`judge.sh` verifies the signed Relate 1.6.0 release, installs it into `.venv`
and the CLI into `tools/relate`, then runs three checks. It ends with
`judge.sh: all checks PASS in <N>s`. Then ask the graph yourself; each `$` line
is a command, followed by the real first lines of its output.

```text
$ ./tailchain.sh why OH5376 --date 2026-09-21
decision: not_controllable (confidence high)
summary: OH5376 DCA→GRR arrived +140 min late; it started 3 flights back (8 h 51 min earlier, scheduled) on OH5626 RDU→DCA: an air-traffic (NAS) delay of 202 min, so it was not the airline's own delay (BTS: NAS).
root: 2026-09-21:OH:5626:RDU (NAS 202 min, 3 hops back)

$ ./tailchain.sh why DL1018 --date 2026-09-20
decision: controllable (confidence high)
summary: DL1018 FLL→RDU arrived +377 min late; it started 2 flights back (7 h 53 min earlier, scheduled) on DL1279 TPA→RDU: a carrier (airline) delay of 392 min, so it was the airline's own delay.

$ ./tailchain.sh search thunderstorms chicago
5 FAA programs match 'thunderstorms chicago' (full-text, then the graph):
  20260919-027 ground stop MDW, thunderstorms, 2026-09-19T10:38Z-11:39Z: 6 flights waited while it was in force (300 min), 8 departed under it; 22 TailChain decisions cite it (22 not the airline's, 0 the airline's)
  ...
  20260919-020 ground stop ORD, thunderstorms, 2026-09-19T09:30Z-10:52Z: 60 flights waited while it was in force (2346 min), 80 departed under it; 179 TailChain decisions cite it (179 not the airline's, 0 the airline's)

$ ./tailchain.sh whatif OH5376 --date 2026-09-21
If OH5626 RDU→DCA had left on time, N613NN's next 8 legs through 2026-09-22 would have arrived with 696 fewer delay minutes (4 late legs → 0), simulated in a Relate transaction and rolled back.

$ ./tailchain.sh precedents 2026-09-21:OH:5376:DCA
Decided before why:2026-09-21:OH:5376:DCA (not_controllable): 126 rooted at RDU (43 controllable, 83 not_controllable); 74 NAS at RDU (74 not_controllable); 17 citing FAA program 20260921-136 (17 not_controllable); 5 about N613NN's earlier flights (1 controllable, 3 not_controllable, 1 untraceable).
```

For agents, `demo/mcp.json` starts TailChain's MCP server (ten read-only tools,
`why_late` to `knock_on_alerts`) and Relate's own (`read_cypher`,
`get_schema`) on the same file, both read-only:

```bash
claude --mcp-config demo/mcp.json
```

## Inspect the graph yourself

`judge.sh` installs Relate's CLI into `tools/relate`; if it printed a note
instead, run `scripts/get-relate-cli.sh`. Always pass `--read-only`: never open
a committed `.rl` file writable.

```bash
RELATE_TELEMETRY=off tools/relate --database bundles/demo.rl --read-only --mode table -c "MATCH p = (:Leg)-[:NEXT_ON_TAIL*3]->(:Leg {id: '2026-09-21:OH:5376:DCA'}) RETURN [l IN nodes(p) | l.carrier + l.flight + ' ' + l.origin + '>' + l.dest + ' +' + toString(l.arr_delay)] AS chain"
```

```text
+----------------------------------------------------------------------------------------------+
| chain                                                                                        |
+----------------------------------------------------------------------------------------------+
| ["OH5626 RDU>DCA +202", "OH5501 DCA>ALB +193", "OH5501 ALB>DCA +168", "OH5376 DCA>GRR +140"] |
```

Afterwards, this prints nothing:

```bash
git status --short bundles/
```

## Limits and Relate issues

- What the data cannot tell (40% of "late aircraft" minutes), the five-day
  window and the small agent eval: [Limits in the README](README.md#limits).
- Three Relate 1.6.0 bugs, each with a repro script:
  [`docs/relate-issues/`](docs/relate-issues/).
