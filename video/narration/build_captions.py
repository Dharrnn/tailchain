"""Builds compositions/captions.html from the narration word timings.

Each caption group is display text plus the number of transcribed tokens it covers, so the
on-screen words (OH5376, 40.9%) can differ from what the voice reads. Run from video/:
    python3 narration/build_captions.py
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFFSETS = {"s1": 0.4, "s2": 8.3, "s3": 16.7, "s4": 27.3, "s5": 46.5, "s6": 57.7,
           "s7": 68.1, "s8": 84.3, "s9": 97.6}  # s10 is the end card's own words: no caption
GROUPS = {
    "s1": [("In September,", 2), ("of all US flight-delay minutes", 6), ("given a cause,", 3),
           ("40.9% were filed", 3), ("as “late aircraft”.", 3)],
    "s2": [("But “late aircraft” is a symptom,", 6), ("not a cause.", 3),
           ("The cause sits on an earlier flight", 7), ("of the same plane.", 4),
           ("So whose delay was it?", 5)],
    "s3": [("TailChain loads every flight", 5), ("into a Relate graph,", 4), ("linking each one", 3),
           ("to the same plane’s next flight.", 6), ("Then it walks a late flight back", 7),
           ("to where the delay began.", 5)],
    "s4": [("Take flight OH5376,", 3), ("Washington to Grand Rapids,", 4), ("140 minutes late.", 3),
           ("Officially: “late aircraft”.", 3), ("TailChain walks the plane back.", 6),
           ("It started three flights back,", 5), ("in Raleigh:", 2), ("an air-traffic delay", 4),
           ("of 202 minutes.", 3), ("Not the airline.", 3)],
    "s5": [("Same official reason:", 3), ("DL1018,", 1), ("Fort Lauderdale to Raleigh.", 4),
           ("Traced back two flights", 4), ("to the airline’s own delay", 5), ("in Tampa.", 2),
           ("The airline.", 2)],
    "s6": [("And the context is connected.", 5), ("An FAA ground stop at Washington", 6),
           ("was in force for 87", 5), ("of the 206 minutes", 4), ("that plane waited in Raleigh.", 5)],
    "s7": [("Agents get the same walk", 5), ("as MCP tools.", 3), ("In a real Claude run,", 5),
           ("it calls why_late,", 4), ("then precedents:", 2), ("TailChain had already decided", 5),
           ("126 cases rooted at Raleigh.", 5), ("74 were air traffic,", 4),
           ("none of them the airline’s.", 5)],
    "s8": [("And it all runs in your browser.", 7), ("Relate, compiled to WebAssembly,", 4),
           ("holds the whole graph in the tab,", 7), ("and shows the Cypher", 4),
           ("behind each answer, timed live.", 5), ("Same answer, word for word,", 5),
           ("as the command line.", 4)],
    "s9": [("The Relate release", 3), ("is signature-verified before install.", 5),
           ("One script checks it all.", 5)],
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
    return TEMPLATE.replace("%DIVS%", "\n".join(divs)).replace("%JS%", "\n".join(js))


TEMPLATE = """<template>
  <style>
    #root { position: absolute; inset: 0; pointer-events: none; }
    .cap { position: absolute; left: 0; width: 1920px; bottom: 116px; text-align: center; opacity: 0; visibility: hidden; }
    .cap span { display: inline-block; font-family: "Inter", sans-serif; font-weight: 600; font-size: 40px; line-height: 1.25;
      color: #111113; background: rgba(255,255,255,0.94); border: 1px solid #e4e4e7; border-radius: 10px; padding: 8px 22px;
      box-shadow: 0 4px 12px rgba(17,17,19,.08); letter-spacing: -0.005em; }
  </style>
  <div id="root" data-composition-id="captions" data-width="1920" data-height="1080">
    <div id="cap-all" class="clip" data-start="0" data-duration="108" data-layout-allow-caption-zone>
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
