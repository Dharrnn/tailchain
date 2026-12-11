# Review: TailChain demo film (cut 2)

<!-- Type: Reference -->

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** TailChain video

## What was built

- **Film:** `tailchain-demo.mp4`, 1920 x 1080, 30 fps, 1:54.6. The target was 1:50 and the hard cap is
  2:00. **Poster:** `poster.png`, 1280 x 720, made from `poster/poster.html` (the graph card under "Same
  official reason. Opposite answers.").
- **Storyline:** the lead's cut-2 beat sheet (`SPEC.md`). Cut 1's scenes are retired.

### Scenes

| Film time | Scene | What plays |
|---|---|---|
| 0-10 | `hook` | Departure board (OH5376, DELAYED, LATE AIRCRAFT), then the real answer and its graph card, "Not the airline." |
| 10-21.4 | `fact` | 40.9% (September 2026, BTS) as a symptom, not a cause; the graph card walked back to the ROOT. |
| 21.4-37.4 | `twin` | The page's two cards; screencast: DL1018, "The airline"; AA5376, the ticket number (MARKETED_BY). |
| 37.4-54.2 | `next` | Forward panel, hub card (35 departures), blast map (85 cancelled, 72 reached). |
| 54.2-65.2 | `whatif` | `./tailchain.sh whatif` output; -696 delay minutes, 4 late legs → 0, rolled back. |
| 65.2-76.6 | `evals` | Agent eval: 24/24 with the tools, 18/24 with the raw graph, 13/24 with the flight record only. |
| 76.6-84 | `ledger` | The Judgment Ledger, `ledger show` for AA2976. |
| 84-94.4 | `watch` | The live watcher's OH5626 alert; 83.5% right over the day, median warning 193 min. |
| 94.4-109.8 | `relate` | One .rl file, a Cypher 25 quantified path, SEARCH then the graph, WASM with OPFS, two MCP servers, `judge.sh` and CI. |
| 109.8-114.6 | `close` | "TailChain. Blame follows the plane." and both links. |

## Every on-screen number, and where it was checked

| Claim | Source |
|---|---|
| 40.9%, 3.70 M of 9.05 M, carrier 29.6%, NAS 24.6% | re-summed from `data/raw/bts/2026-09.zip` |
| The graph card, DL1018 and AA5376 answers | real page, captured after the full graph loaded |
| 35 departures at Washington and Philadelphia; three later flights, up to 190 min | the page's hub and forward cards (`facts.json`) |
| 85 cancelled, 72 legs reached in 1-4 hops (22, 19, 16, 15 per hop) | the page's blast panel; same as `./tailchain.sh blast --airport PHL ...` |
| -696 minutes, 8 legs, 4 → 0 late, rolled back | `./tailchain.sh whatif OH5376 --date 2026-09-21` (`capture/terminal/whatif.txt`) |
| 24/24, 18/24, 13/24; Claude Sonnet, n = 24 | `results/agent_eval_before_after.json`, `docs/agent-eval.md` |
| 24 judgments, 48 commits, 12 Decisions, 11 of 12 agree; AA2976 cites 511 carrier minutes | `results/ledger_summary.json`; `ledger show` (`capture/terminal/ledger.txt`) |
| OH5376 +178 carried, 3 h 28 min ahead | a real `replay` + `watch` run (`capture/terminal/watch.txt`) |
| 83.5% of 3,729 flags right, median 193 min, base rate 33.5% | `results/live_alert_quality.json` (3,113 of 3,729; 6,749 of 20,119) |
| The O'Hare ground stop: 60 waited, 179 cite it | `./tailchain.sh search thunderstorms chicago` (`capture/terminal/search.txt`) |
| `bundles/demo.rl` is 18 MB (18,042,880 bytes), and the node and relationship counts | `ls`, README, and the page's Under the hood |
| The QPP agrees on 8,218 of 8,699 Decisions | README |
| `judge.sh: all checks PASS in 4s`; CI success | a fresh `./judge.sh` on this checkout; `gh run list --workflow CI` (latest completed run: success) |

## Choices that go beyond the beat sheet

- **The eval shows a third row, the raw Relate graph at 18/24.** `docs/agent-eval.md` now says the 24/24
  arm relays TailChain's computed verdict. The row text says so, and the raw-graph arm (no stored
  verdicts, 23 of 24 runs walked `NEXT_ON_TAIL` themselves) is the honest test of the graph. The voice
  says only 24 and 13, as briefed.
- **The page's forward card says "Flagged 3 h 30 min ahead" for OH5376.** The watcher's alert says
  3 h 28 min. They are different moments, the departure at 21:28Z against the 21:30Z replay step. Only
  the watcher's figure is spoken or enlarged.
- **Display text is shortened in two places, never edited:**
  - Terminal paths: `--into live/` is shortened from the scratch path the replay actually wrote to.
  - Ledger and watcher lines are cut with "…".

## Measured, looked at, and not checked

### Measured

- `hyperframes check`: 0 errors.
- Voice clips normalised to -16 LUFS and played at 0.85.
- The rendered mix measures -14.9 LUFS integrated, -2.1 dBTP true peak, with no clipping
  (`hyperframes audio`).

### Looked at

- Snapshot sheets at every QA time.
- The review set: beats, 9 seams, and the phone sheets.
- Blank frames at four seams were fixed: the incoming scenes now enter by blur or by a slide, not from
  empty.

### Not checked

- Nobody listened to the sound.
- The narration is Kokoro `af_heart`, read locally. HeyGen voices were refused on this sign-in
  (`hf_subscription_required`).

## Warnings kept on purpose

- **`line_unread`:**
  - The montage code panels in `relate`. The highlighted line is the read, not the whole panel.
  - The long CLI and ledger lines, which show that the real output exists.
- **`text_below_floor`:**
  - The departure board's column labels.
  - Terminal headers and footers.
- **`nested_media_start_basis_ambiguous`:** the screencast's `data-start` is meant to be local to its
  scene.

## Weakest shot, and what I would change with more time

- **Weakest shot:** the Relate montage (94-110 s). Each panel holds about 2 s, so it reads as proof
  that the pieces exist, not as an explanation.
- **What I would change:** with more time, cut one panel and hold the SEARCH → graph panel longer.

## Re-capture and re-render

1. Serve the repo root:
   `python3 -m http.server 8940 --bind 127.0.0.1 --directory ..`.
2. From `video/`, run `node capture/capture.mjs`. To redo only some parts, set `ONLY=oh,twin,hood,pair`.
3. Copy `assets/capture/oh-cx-3x.png` to `poster/`.
4. Render the film: `npx hyperframes render -q delivery --video-frame-format png -o tailchain-demo.mp4`.
5. Render the poster: `npx hyperframes snapshot poster/poster.html --at 0`, then scale the frame to
   1280 x 720.

The twin screencast's event times are in `assets/capture/twin.marks.json`. The `twin` scene assumes the
DL1018 typing at 0.8 s and AA5376 at 7.0 s (media time). After a re-capture, check them with
`npx hyperframes snapshot --at 24,27.5,31.5,35`.
