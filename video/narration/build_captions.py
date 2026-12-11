"""Builds compositions/captions.html from the narration word timings.

Each caption group is display text plus the number of transcribed tokens it covers, so the
on-screen words (OH5376, 40.9%) can differ from what the voice reads. Run from video/:
    python3 narration/build_captions.py
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFFSETS = {"s1": 0.4, "s2": 10.2, "s3": 21.6, "s4": 37.6, "s5": 54.4, "s6": 65.4,
           "s7": 76.8, "s8": 84.2, "s9": 94.6}  # s10 is the end card's own words: no caption
DURATION = 114.6
GROUPS = {
    "s1": [("Your flight’s late.", 3), ("The airline says: “late aircraft”.", 5),
           ("TailChain asks a Relate graph", 6), ("whose delay it really was.", 5),
           ("For this flight: not the airline.", 6)],
    "s2": [("In September, 40.9%", 3), ("of US delay minutes given a cause", 7),
           ("were filed as “late aircraft”.", 5), ("That’s a symptom, not a cause.", 6),
           ("It sits on an earlier flight", 6), ("of the same plane.", 4)],
    "s3": [("Same official reason, opposite answer:", 5), ("DL1018 traces back two flights", 5),
           ("to the airline’s own delay in Tampa.", 7), ("Type the ticket number, AA5376,", 5),
           ("and the graph finds the flight", 6), ("American sold and PSA operated.", 5)],
    "s4": [("It looks forward too.", 4), ("The delay rode into three later flights,", 7),
           ("and left 35 hub departures", 5), ("it could no longer connect to,", 6),
           ("at Washington and Philadelphia.", 4), ("Around Philadelphia,", 2), ("85 cancelled departures", 3),
           ("reached 72 more flights,", 4), ("one to four hops later.", 5)],
    "s5": [("What if OH5626 had left on time?", 8), ("In a Relate transaction,", 4),
           ("the plane’s next eight legs", 5), ("lose 696 delay minutes.", 4), ("Then it rolls back.", 4)],
    "s6": [("Agents get the same graph.", 5), ("Claude answered “was it the airline?”", 6),
           ("correctly 24 of 24 times", 5), ("with TailChain’s tools,", 4), ("and 13 of 24", 4),
           ("with only the flight’s own record.", 6)],
    "s7": [("Three Claude Sonnet agents", 4), ("judged open cases at once,", 5), ("in one shared Relate graph.", 5)],
    "s8": [("And a live watcher flagged OH5376", 8), ("3 h 28 min ahead.", 6), ("Over a whole day,", 4),
           ("83.5% of its flags were right.", 6)],
    "s9": [("It’s all a single 18 MB Relate file:", 8), ("Cypher 25 paths,", 3),
           ("full-text search, then the graph,", 6), ("WebAssembly in your browser tab,", 6),
           ("and two MCP servers on the same file.", 8), ("The signed release is verified,", 5),
           ("and every check passes.", 4)],
}


def words(line_id):
    d = json.loads((ROOT / "narration" / f"{line_id}.words.json").read_text())
    return d["words"] if isinstance(d, dict) else d


def build():
    groups = []
    for lid, defs in GROUPS.items():
        w = words(lid)
        if sum(n for _, n in defs) != len(w):
            raise SystemExit(f"{lid}: groups cover {sum(n for _, n in defs)} tokens, transcript has {len(w)}")
        i = 0
        for text, n in defs:
            first, last = w[i], w[i + n - 1]
            groups.append({"text": text, "start": OFFSETS[lid] + first["start"] - 0.05,
                           "end": OFFSETS[lid] + last["end"] + 0.2})
            i += n
    for a, b in zip(groups, groups[1:]):  # one group at a time
        a["end"] = min(a["end"], b["start"] - 0.02)
    return groups


def render(groups):
    divs, js = [], []
    for k, g in enumerate(groups):
        gid = f"cap-{k}"
        divs.append(f'      <div id="{gid}" class="cap"><span>{html.escape(g["text"])}</span></div>')
        js.append(f'    show("#{gid}", {g["start"]:.2f}, {g["end"]:.2f});')
    return TEMPLATE.replace("%DIVS%", "\n".join(divs)).replace("%JS%", "\n".join(js)).replace("%DUR%", str(DURATION))


TEMPLATE = """<template>
  <style>
    #root { position: absolute; inset: 0; pointer-events: none; }
    .cap { position: absolute; left: 0; width: 1920px; bottom: 116px; text-align: center; opacity: 0; visibility: hidden; }
    .cap span { display: inline-block; font-family: "Inter", sans-serif; font-weight: 600; font-size: 40px; line-height: 1.25;
      color: #111113; background: rgba(255,255,255,0.94); border: 1px solid #e4e4e7; border-radius: 10px; padding: 8px 22px;
      box-shadow: 0 4px 12px rgba(17,17,19,.08); letter-spacing: -0.005em; }
  </style>
  <div id="root" data-composition-id="captions" data-width="1920" data-height="1080">
    <div id="cap-all" class="clip" data-start="0" data-duration="%DUR%" data-layout-allow-caption-zone>
%DIVS%
    </div>
  </div>
  <script>
    const tl = gsap.timeline({ paused: true });
    const show = (sel, a, b) => {
      tl.set(sel, { visibility: "visible" }, a);
      tl.fromTo(sel, { opacity: 0 }, { opacity: 1, duration: 0.1, ease: "power2.out" }, a);
      tl.to(sel, { opacity: 0, duration: 0.1, ease: "power2.in" }, b - 0.1);
      tl.set(sel, { opacity: 0, visibility: "hidden" }, b);
    };
%JS%
    window.__timelines["captions"] = tl;
  </script>
</template>
"""

if __name__ == "__main__":
    gs = build()
    (ROOT / "compositions" / "captions.html").write_text(render(gs))
    print(f"{len(gs)} caption groups, {gs[0]['start']:.2f}s to {gs[-1]['end']:.2f}s")
