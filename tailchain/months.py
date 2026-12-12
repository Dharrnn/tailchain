"""Build whole-month stores stores/<YYYY-MM>.rl, with verdicts (Decisions), for Jan-Sep 2026.

Reuses the demo build (tailchain/demo.py): month_parts(month), subset(parts, dates=<every date in
the month>), store.write_store, decisions.run, compact. FAA advisories and IEM weather exist only for
the September demo days (data/derived/faa_demo.json, weather_demo.json), so whole-month stores are
built with faa=None and weather=None: no advisory or weather evidence in these stores. Delay
fingerprints (similar.add_fingerprints) are skipped to keep the build fast.

Run from the repo root:  PYTHONPATH=. .venv/bin/python -m tailchain.months 2026-01 2026-02 ...
"""
from __future__ import annotations

import calendar
import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

STORES = Path("stores")
MAX_PARALLEL = int(os.environ.get("MONTHS_PARALLEL", 5))


def month_dates(month: str) -> tuple[str, ...]:
    """Every ISO date in `month` (YYYY-MM), in order."""
    year, mon = (int(x) for x in month.split("-"))
    days = calendar.monthrange(year, mon)[1]
    return tuple(f"{year:04d}-{mon:02d}-{d:02d}" for d in range(1, days + 1))


def build_month(month: str, out=None, computed_at="2026-12-12"):
    from tailchain import build, decisions, demo, store
    t0 = time.time()
    final = Path(out) if out else STORES / f"{month}.rl"
    final.parent.mkdir(parents=True, exist_ok=True)
    aside = final.with_suffix(".building.rl")   # build aside, then swap in (readers stay unblocked)
    carriers = build.load_carriers(demo.RAW / "ref" / "unique_carriers.csv")
    parts = demo.month_parts(month)
    sub = demo.subset(parts, dates=month_dates(month), faa=None)
    sub["weather"] = None
    counts = store.write_store(aside, carriers=carriers, **sub)
    print(json.dumps(counts, indent=1), flush=True)
    line = decisions.run(aside, computed_at)
    print(line, flush=True)
    demo.compact(aside)
    os.replace(aside, final)
    secs = time.time() - t0
    print(f"[{month}] built {final}: legs={len(sub['legs'])} wall={secs:.0f}s :: {line}", flush=True)
    return dict(month=month, legs=len(sub["legs"]), decisions=line, seconds=round(secs))


def _one(month):
    log = STORES / f"{month}.log"
    with open(log, "a") as fh:
        sys.stdout = sys.stderr = fh
        try:
            return build_month(month)
        except Exception as e:  # report and keep the other months going
            import traceback
            traceback.print_exc()
            return dict(month=month, error=f"{type(e).__name__}: {e}")


def main(months):
    STORES.mkdir(exist_ok=True)
    with Pool(min(MAX_PARALLEL, len(months))) as pool:
        for r in pool.imap_unordered(_one, months):
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or [f"2026-{m:02d}" for m in range(1, 10)])
