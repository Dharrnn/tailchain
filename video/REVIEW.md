# Review: TailChain demo film

<!-- Type: Reference -->

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** TailChain video

## What was built

- **Film:** `tailchain-demo.mp4`, 1920 x 1080, 30 fps, 109 s (1:49). **Poster:** `poster.png`,
  1280 x 720, taken from the frame at 45.6 s.
- **Storyline:** A, "Follow the plane" (`STORYLINES.md`). The other two were not built:
  - B, a courtroom, which invites "owed" language.
  - C, a departure board, which never tells the walk.

### Scenes

| Time | Scene | What plays |
|---|---|---|
| 0-16.4 | `hook` | The 40.9% bar. "Late aircraft" is struck through as a symptom. OH5376's card with three unknown earlier legs. |
| 16.4-27 | `graph` | `:Leg` nodes and `NEXT_ON_TAIL`, thousands of chains, three counts, then the real page's graph view. |
| 27-46.2 | `walk` | Three hops back to OH5626, NAS 202. "Not the airline." |
| 46.2-57.4 | `contrast` | Real screencast: DL1018 typed and looked up, "The airline". Then the page's two cards. |
| 57.4-67.8 | `context` | The real graph's `WAITED_DURING {overlap_min: 87}`, then the timeline of the 206-minute wait. |
| 67.8-84 | `agent` | The real Claude run on the MCP tools, with 126, 74 and 17 highlighted. |
| 84-97.3 | `browser` | Live badge and the 75,448-leg load line, Under the hood counts, the Cypher sheet with PROFILE, and the CLI next to the page with the same words. |
| 97.3-109 | `close` | `judge.sh` output, then the end card. |

## Real and designed

### Real

- Every page frame is the real page, served from the repo and captured live in a fresh Chromium
  profile after the whole graph loaded ("Live in 18.9 s: 75,448 legs ..."). That covers
  `assets/capture/*.png` and the DL1018 screencast.
- The terminal text is real output:
  - `tailchain why`, saved in `capture/terminal/why-*.txt`.
  - `./judge.sh`, saved in `capture/terminal/judge.txt`. The film shows lines from it unchanged.
- The agent lines are quoted unedited from `demo/agent-runs/oh5376.md`.
- The tool results are excerpts of that file's JSON. The keys and values are unchanged and only
  compacted onto fewer lines.

### Designed

- The hook bar, drawn from BTS September 2026 numbers that were re-summed from
  `data/raw/bts/2026-09.zip`: 40.9 / 29.6 / 24.6 / 4.7 / 0.1%, 3.70 M of 9.05 M.
- The leg cards and hops. Their numbers come from the CLI's chain.
- The node field. It is illustrative, and the counts on it are real.
- The FAA timeline. Its times come from the page and the brief.
- The end card.

### Taken from the lead, not re-run here

- "80 Python tests and 36 node tests pass". `.venv` has no pytest.

## Measured, looked at, and not checked

### Measured

- `hyperframes check`: 0 errors.
- Loudness of each voice clip: normalised to -16 LUFS, peak -1.5 dBTP.
- The music bed sits at volume 0.15 under the voice. That is about -30 LUFS.
- The rendered mix (`hyperframes audio`) measures -14.7 LUFS integrated, -1.0 dBTP true peak, with
  no clipping. To get there, the voice clips play at `data-volume` 0.85. The first render measured
  -13.4 LUFS.

### Looked at

- Snapshot sheets at the QA times in `SPEC.md`.
- The review set: beats, 7 seams, and the phone sheet.

### Not checked

- Nobody listened to the sound. Levels and hit times were measured, not heard.
- The voice is Kokoro `af_heart`, read locally.
- The transcript heard "Claude" as "clod". Kokoro may say it slightly oddly.

## Fixed in review

| Time | Shot | Problem → fix |
|---|---|---|
| 15.6 s | Hook card | The route wrapped and pushed the "late aircraft" line out of the card → set the route as codes (`DCA → GRR`) with a city line, like the walk cards. |
| 48.5 s | Contrast | Page coordinates were taken from the wrong capture scale, so the form sat off-frame → re-measured from the screencast. The camera now follows the page's own scroll. |
| 63-66 s | Context | Dashed drop lines crossed the advisory and wait labels → moved both labels clear of the lines. |
| 95.5 s | Browser | The page summary rendered at about 15 px → re-captured `#dir .summary` in a 900 px tab (`oh-summary-narrow.png`), so it shows at about 34 px. |
| 16.4, 27, 67.8, 97.3 s | Seams | Incoming scenes faded up from an empty ground for 2-3 frames → they now enter by blur or by a slide only. |
| 17-23 s | Graph counts | The counts swapped too fast to read → they now stack, each held until the cut. |

## Warnings kept on purpose

- **`text_below_floor`:**
  - Browser chrome URLs are marked `data-layout-ignore`.
  - `NEXT_ON_TAIL` labels on the zoomed-out field.
  - Card details at the 0.7 overview. Each was read at full size during its hop.
  - Terminal footers.
- **`line_unread`:**
  - The long CLI summary and the agent's FAA line are on screen to show they exist and match, not
    to be read in full.
  - The hop labels are read during the hop.

## Weakest shot, and what I would change with more time

- **Weakest shot:** the zoomed-out graph field (19-23 s). It reads as "many chains", but the
  chains are abstract.
- **What I would change:** a real sample of tail chains from `bundles/demo.rl`, laid out by
  aircraft, would make it true as well as illustrative.

## The voice

- HeyGen Voice Turbo was refused on this sign-in with `hf_subscription_required` ("a HyperFrames
  Pro feature"), so nothing was charged.
- The narration is Kokoro-82M `af_heart`, run locally (`npx hyperframes tts`).
- To re-voice with HeyGen once a plan allows it, regenerate `assets/voice/s1..s10.wav` from
  `narration/s*.txt`. Then re-transcribe to `narration/s*.words.json`, run
  `python3 narration/build_captions.py`, and re-time the scene cues if the clip lengths change.

## Re-capture and re-render

1. Serve the repo root:
   `python3 -m http.server 8940 --bind 127.0.0.1 --directory ..`.
2. From `video/`, run `npm i`, then `node capture/capture.mjs`. To redo only some parts, set
   `ONLY=oh,lookup,dl,narrow`.
3. Render: `npx hyperframes render -q delivery --video-frame-format png -o tailchain-demo.mp4`.

The DL1018 screencast timing drives the `contrast` scene and the typing and click sounds (47.6 s
and 49.12 s). After a re-capture, check them with `npx hyperframes snapshot --at 47.6,49.2,51,55`.
