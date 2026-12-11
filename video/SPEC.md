# SPEC: TailChain demo film

<!-- Type: Reference -->

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** TailChain video (storyline A in `STORYLINES.md`)

```text
GOAL:    a judge understands in one viewing that "late aircraft" is a symptom, that TailChain walks the
         plane back through a Relate graph to whose delay it was, and that the page, CLI and agent tools
         are real and give the same answer.
OUTPUT:  HyperFrames, 1920 x 1080, 30 fps -> tailchain-demo.mp4; poster.png 1280 x 720.
TIME:    108 s x 30 = 3240 frames. Narrated: the voice is the clock (no beat grid; calm bed).
LOOK:    the product's page tokens (web/first.css), not a new palette:
         ground #fafaf9 flat (no grain, no vignette); cards #ffffff, 1 px #e4e4e7 border,
         shadow 0 16px 40px rgba(17,17,19,.10); radius 14 px.
         ink #111113, ink-2 #52525b, ink-3 #71717a.
         colour = whose delay it was, nowhere else: not the airline's #b45309 (wash #fffbeb,
         border #fde68a); the airline's #b91c1c (wash #fef2f2); "late aircraft" grey #a1a1aa;
         Relate/live blue #1d4ed8 only on the live dot. BTS-agrees green #047857 at 28 px only.
         display Inter 700, 96-220 px, tracking -0.03em; body Inter 500 34-44 px;
         codes and terminals JetBrains Mono 500, 26-34 px.
         terminal object: #111113 window, radius 16, 3 window dots, text #e4e4e7, 30 px mono.
         browser object: white chrome bar 64 px with the real URL, screenshot under it.
OBJECTS: a flight leg card (route, flight number, delay, BTS's code); the plane's day as cards
         linked by turn arrows that carry the minutes passed on; a :Leg node; a terminal; a browser
         window holding the real page.
MOTION:  enter expo.out 0.6 s; camera power2.inOut 0.8-1.2 s; exit power3.in 0.3 s;
         titles: per-word blur 6 px -> 0, 0.13 s, 0.07 s apart; numbers count up 1.2 s then hold.
         staggers 60-120 ms. One hero move per shot.
SHOTS (film seconds):
  0.0-8.3    hook. Frame 0: the 9.05 M-minute bar. Segments fill (carrier red, NAS/weather/security
             orange), the grey late-aircraft share last; "40.9%" counts up on "forty point nine".
             Source line: BTS On-Time data, Sept 2026, 3.70 M of 9.05 M. -> s2
  8.3-16.4   "late aircraft" struck through: a symptom. The grey share morphs into OH5376's leg card;
             three dashed earlier legs of N613NN slide in left; "Whose delay was it?" -> carried card
  16.4-22.9  graph: the cards become :Leg nodes, NEXT_ON_TAIL arrows draw; the row joins thousands of
             tail chains; counts swap one at a time: 75,448 legs / 67,072 NEXT_ON_TAIL / 5,224
             aircraft, bundles/demo.rl 18 MB. -> dip cut
  22.9-27.0  real page "The walk, in the graph" in the browser, camera pans right to left along the walk.
  27.0-46.2  hero walk: OH5376 card big (+140, officially late aircraft); camera hops left three turns
             (12 absorbed +156 passed on / +193 passed on / 16 absorbed +186 passed on) to OH5626
             RDU->DCA, NAS 202 min, "it started here"; pull back to all four; "Not the airline."
  46.2-57.4  real screencast: OH5376's live answer, DL1018 typed and looked up, "The airline: its own
             delay at Tampa, two flights earlier", the plane's day; then the page's two cards:
             same official reason, opposite answers.
  57.4-67.8  context: the real graph's WAITED_DURING {overlap_min: 87} -> FAA ground stop, DCA; then the
             206-min wait at RDU with the 18:33-20:00Z ground stop band, 87 min overlap: "in force while
             it waited".
  67.8-84.0  agent: terminal, "real Claude run" (demo/agent-runs/oh5376.md, unedited lines): why_late,
             precedents, the answer; 126 -> 74 -> 17 highlighted as spoken.
  84.0-97.3  browser: live badge and the 75,448-leg load line; Under the hood counts; the Cypher sheet
             with "Median of 5 PROFILE runs"; the CLI summary and the page summary, same words.
  97.3-103.0 trust: judge.sh real output: signature ok ... all checks PASS.
  103.0-108  end card: the TailChain mark, "Blame follows the plane.", github.com/Dharrnn/tailchain.
BANNED:  dark void ground; glow, particles, gradients, glass; cream-paper serif look; mono caps
         labels as decoration; pills (captions use a 10 px-radius plate); three cards in a row;
         KPI grids (counts are one line at a time); title over a dimmed screenshot; a docked logo;
         every element fading up; titles that drift after landing; "caused" for the FAA program;
         "proof" for BTS agrees; any spoken rounded count.
QA:      t=0 bar visible; t=5.5 40.9% legible; t=15 question + dashed legs; t=21 counts; t=25 real
         graph; t=41 root card orange with 202; t=45 all four cards + verdict; t=50 typed DL1018;
         t=55 airline answer; t=56.5 pair cards; t=64 overlap 87; t=78 126/74 lines; t=90 PROFILE;
         t=95 identical summaries; t=101 PASS line; t=106 end card. Captions never over key text.
```
