# SPEC: TailChain demo film (cut 2)

<!-- Type: Reference -->

- **Status:** Live
- **Last reviewed:** 2026-12-11
- **Owner:** TailChain video

Cut 2 follows the lead's beat sheet, written after four judges reviewed cut 1. Their main note was that the
film opened on an abstract bar, so Relate and the graph appeared late, and the walk read as a straight line.
Cut 2 opens on the human problem and shows the answer's graph card by 0:10. The rest of the film covers the
twin flight, the forward view, the what-if, the agents, and Relate itself.

```text
GOAL:    by 0:10 a judge has seen a late flight, the official "late aircraft", and the real graph card
         (legs on NEXT_ON_TAIL, aircraft, airports, hub bank, FAA advisory, derived Decision) that
         answers "not the airline". By the end they know the same graph serves the page, the CLI,
         the agents, and a live watcher, all in one Relate file.
OUTPUT:  HyperFrames, 1920 x 1080, 30 fps -> tailchain-demo.mp4; poster.png 1280 x 720 (poster/poster.html).
TIME:    114.6 s x 30 = 3438 frames. Narrated (Kokoro af_heart at 1.07x): the voice is the clock.
LOOK:    the product's page tokens: ground #fafaf9; ink #111113 / #52525b / #71717a;
         not the airline's #b45309, the airline's #b91c1c, live blue only on the page's own dot;
         Inter 700 display 52-220 px, JetBrains Mono for code, terminals and the departure board.
         The board is #111113 with #1f1f23 split-flap tiles, 54 px mono, and amber #f59e0b status.
         Terminals are #111113, radius 16, 23-28 px mono. Real page stills sit in white windows.
OBJECTS: a split-flap departure board; the page's graph card; the page's lookup box; the forward
         panel, hub-bank card and blast map; terminals; a scorecard of 24 dots per arm; a .rl file.
MOTION:  enter expo.out 0.3-0.6 s; camera power2.inOut 0.6-1.5 s; montage panels blur-swap 0.15 s;
         split-flap tiles scramble, then land left to right.
SHOTS (film seconds):
  0-4.4      departure board: OH5376 GRAND RAPIDS, ON TIME flips to DELAYED, then the reason flips
             to LATE AIRCRAFT.
  4.3-10     the real answer: "Not the airline: air-traffic delay at Raleigh, three flights earlier"
             with its graph card; the headline is underlined on "not the airline".
  10-18.6    40.9% counts up over the September BTS bar; "late aircraft" is struck through: a symptom,
             not a cause.
  18.6-21.4  the graph card, close: the camera walks from the asked leg back along NEXT_ON_TAIL to
             the ROOT, with WAITED_DURING {overlap_min: 87} to FAA Advisory 136.
  21.4-37.4  the page's two cards, then a real screencast: DL1018 typed, "The airline: its own delay
             at Tampa, two flights earlier." with its graph card; AA5376 typed, "Ticket number AA5376
             is sold by American Airlines (AA) and operated by OH as OH5376."
  37.4-54.2  what happens next: the forward panel; the hub card (35 departures it could not connect
             to at Washington and Philadelphia); the blast map (PHL: 85 cancelled, 72 legs reached
             1-4 hops later).
  54.2-65.2  the what-if: real CLI output, then -696 delay minutes and 4 late legs -> 0; BEGIN ...
             ROLLBACK, store unchanged.
  65.2-76.6  the agent eval: tools 24/24, raw Relate graph 18/24, flight record only 13/24.
  76.6-84    the Judgment Ledger: 24 judgments, 48 commits; `ledger show` AA2976, where both agents
             say controllable and cite 511 carrier minutes.
  84-94.4    the live watcher: replay + watch, the OH5626 alert (OH5376 +178 carried, 3 h 28 min
             ahead); the whole day: 83.5% of 3,729 late-inbound flags right, median warning 193 min.
  94.4-109.8 Relate, connected: the .rl file and its counts; the Cypher 25 quantified path; SEARCH
             "thunderstorms chicago" -> the O'Hare ground stop (60 waited, 179 cite it); the page in
             WASM, kept in OPFS; demo/mcp.json with two servers on one file; judge.sh PASS and CI
             success.
  109.8-114.6 end card: TailChain, "Blame follows the plane.", dharrnn.github.io/tailchain,
             github.com/Dharrnn/tailchain.
BANNED:  dark void ground (dark panels are objects on the light ground); glow, particles, gradients;
         three cards in a row of our own (the page's own cards are shown as the page);
         KPI grids of our own; titles drifting after they land;
         "caused" for an FAA program; "proof" for "BTS agrees" or for agent agreement;
         calling "can't tell" either answer; "owed"; rounded counts in the voice.
QA:      t=0 board readable (ON TIME); t=3.6 DELAYED / LATE AIRCRAFT; t=6 graph card + headline;
         t=9.2 underline; t=17.5 struck label; t=20.6 ROOT + advisory legible; t=27.5 DL1018 answer;
         t=35 AA5376 sold line; t=46 hub card 35; t=52.5 85/72; t=62.5 -696; t=75.5 three rows;
         t=80.5 511; t=92.5 83.5%; t=96-108.6 montage; t=113 end card.
```
