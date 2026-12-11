"""Build bundles/demo.rl: the demo days of the September month (04 §3), from the parsed month."""
from __future__ import annotations

import json
import pickle
import sys
from collections import Counter
from pathlib import Path

from tailchain import build, store

DEMO_DATES = ("2026-09-19", "2026-09-20", "2026-09-21", "2026-09-22")
RAW = Path("data/raw")


def month_parts(month="2026-09"):
    tz, info = build.load_reference(RAW / "ref")
    legs, side, stats = build.read_legs(RAW / "bts" / f"{month}.zip", tz)
    by_id = {l["id"]: l for l in legs}
    marketed = build.load_marketing(RAW / "mkt" / f"{month}.zip", by_id)
    banks, dep_in, arr_in = build.hub_banks(legs, marketed, tz)
    airports = {}
    for code, s in side.items():
        i = info.get(code, {})
        airports[code] = {"name": i.get("name") or s["city"] or code, "state": s["state"], "tz": tz[code],
                          "city": s["city"], "lat": i.get("lat"), "lon": i.get("lon")}
    links = build.link_next_on_tail(legs)
    return dict(legs=legs, airports=airports, marketed=marketed, banks=banks, departs_in=dep_in,
                arrives_in=arr_in, stats=stats, links=links)


def subset(parts, dates=DEMO_DATES, faa=None):
    # legs dated in `dates`, plus their upstream chain (NEXT_ON_TAIL predecessors dated on/after the first date)
    prev = {b: a for a, b, _ in parts["links"]}
    by_id = {l["id"]: l for l in parts["legs"]}
    ids = {l["id"] for l in parts["legs"] if l["date"] in dates}
    for lid in list(ids):
        p = prev.get(lid)
        while p is not None and p not in ids and by_id[p]["date"] >= dates[0]:
            ids.add(p)
            p = prev.get(p)
    keep = [l for l in parts["legs"] if l["id"] in ids]
    links = [x for x in parts["links"] if x[0] in ids and x[1] in ids]
    dep_in = {k: v for k, v in parts["departs_in"].items() if k in ids}
    arr_in = {k: v for k, v in parts["arrives_in"].items() if k in ids}
    used = set(dep_in.values()) | set(arr_in.values())
    banks = [b for b in parts["banks"] if b["id"] in used]
    return dict(legs=keep, airports=parts["airports"], links=links,
                marketed={k: v for k, v in parts["marketed"].items() if k in ids},
                banks=banks, departs_in=dep_in, arrives_in=arr_in, faa=faa)


def compact(path: Path):
    """relate clone into a fresh file, then replace: the writes leave a WAL in the store (04 §1, §4)."""
    import os, subprocess
    cli = Path("tools/relate")
    if not cli.exists():
        print("  (tools/relate missing: store left uncompacted; run scripts/get-relate-cli.sh)")
        return
    tmp = path.with_suffix(".clone.rl")
    if tmp.exists():
        tmp.unlink()
    subprocess.run([str(cli), "clone", str(path), str(tmp)], check=True, capture_output=True,
                   env={**os.environ, "RELATE_TELEMETRY": "off"})
    before = path.stat().st_size
    os.replace(tmp, path)
    print(f"  compacted {path}: {before / 1e6:.1f} -> {path.stat().st_size / 1e6:.1f} MB")


def main(out="bundles/demo.rl", computed_at="2026-12-10"):
    carriers = build.load_carriers(RAW / "ref" / "unique_carriers.csv")
    parts = month_parts()
    faa_path = Path("data/derived/faa_demo.json")
    faa = json.loads(faa_path.read_text()) if faa_path.exists() else None
    wx_path = Path("data/derived/weather_demo.json")
    sub = subset(parts, faa=faa)
    sub["weather"] = json.loads(wx_path.read_text()) if wx_path.exists() else None
    final, out = Path(out), Path(out).with_suffix(".building.rl")   # build aside, then swap in (readers stay unblocked)
    counts = store.write_store(out, carriers=carriers, **sub)
    print(json.dumps(counts, indent=1))
    from tailchain import decisions
    print(decisions.run(out, computed_at))
    from tailchain import similar
    similar.add_fingerprints(str(out))  # 12-dim delay fingerprints + VECTOR INDEX decision_fp
    compact(Path(out))
    import os
    os.replace(out, final)
    print(f"built {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
