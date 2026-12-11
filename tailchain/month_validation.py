"""Spec vs ours for every month: the legs table and the marketing/banks columns of replicate/02-data.md §9.

Computed straight from the raw BTS zips with build.read_legs / link_next_on_tail / load_marketing / hub_banks (no
store is built). Registry, weather and FAA columns, and store bytes, are reported "not built".
Writes results/month_validation.json and docs/month-validation.md.
"""
from __future__ import annotations

import gc
import json
import sys
from collections import Counter
from pathlib import Path

from tailchain import build

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "data" / "month_spec.json"
OUT_JSON = ROOT / "results" / "month_validation.json"
OUT_MD = ROOT / "docs" / "month-validation.md"
MONTHS = [f"2026-{m:02d}" for m in range(1, 10)]

# (cell key, label, table of 02 §9)
CHECKED = [("legs", "Legs"), ("cancelled", "Cancelled"), ("diverted", "Diverted"), ("tails", "Tails"),
           ("legs_without_tail", "Legs without tail"), ("next_on_tail", "NEXT_ON_TAIL"),
           ("gap_out_of_range", "gap_out_of_range"), ("station_mismatch", "station_mismatch"),
           ("airports", "Airports"), ("rejected", "Rejected rows (reason: count)"),
           ("marketing_rows", "Marketing rows"), ("matched", "Marketing matched"), ("no_leg", "Marketing no_leg"),
           ("dest_mismatch", "Marketing dest_mismatch"), ("legs_without_marketing_row", "Legs with no marketing row"),
           ("banks", "Banks"), ("hubs", "Hubs")]
NOT_BUILT = [("store_bytes", "Store bytes"), ("weather_hours", "WeatherHours"),
             ("registry_matched", "Registry matched"), ("registry_not_found", "Registry not found"),
             ("registry_dereg", "Registry dereg"), ("registry_models", "Registry models"),
             ("advisories", "Advisories"), ("under_advisory", "UNDER_ADVISORY"), ("waited_during", "WAITED_DURING")]


def compute_month(month: str, tz: dict, raw: Path = ROOT / "data" / "raw") -> dict:
    """Every checked cell for one month, from the raw zips."""
    legs, airports, st = build.read_legs(raw / "bts" / f"{month}.zip", tz)
    rot = Counter()
    links = build.link_next_on_tail(legs, rot)
    by_id = {l["id"]: l for l in legs}
    mst = Counter()
    marketed = build.load_marketing(raw / "mkt" / f"{month}.zip", by_id, stats=mst)
    banks, _, _ = build.hub_banks(legs, marketed, tz)
    cancelled = sum(1 for l in legs if l["cancelled"])
    diverted = sum(1 for l in legs if l["diverted"])
    rejected = {k: v for k, v in st.items() if k in ("duplicate_leg_id", "no_schedule", "unknown_airport_tz",
                                                       "no_carrier_or_flight", "bad_flight_date")}
    cells = {"legs": len(legs), "cancelled": cancelled, "diverted": diverted,
             "tails": len({l["tail"] for l in legs if l["tail"]}),
             "legs_without_tail": sum(1 for l in legs if not l["tail"]), "next_on_tail": len(links),
             "gap_out_of_range": rot["gap_out_of_range"], "station_mismatch": rot["station_mismatch"],
             "airports": len(airports), "rejected": rejected,
             "marketing_rows": sum(v for k, v in mst.items() if k in (
                 "matched", "no_leg", "dest_mismatch", "second_row_for_leg", "no_flight_number", "duplicate_skipped")),
             "matched": mst["matched"], "no_leg": mst["no_leg"], "dest_mismatch": mst["dest_mismatch"],
             "legs_without_marketing_row": len(legs) - len(marketed),
             "banks": len(banks), "hubs": len({(b["carrier"], b["airport"]) for b in banks})}
    for k in ("duplicate_skipped", "no_flight_number", "second_row_for_leg", "tail_mismatch"):
        cells[f"marketing_{k}"] = mst[k]
    cells["flown"] = len(legs) - cancelled - diverted
    return cells


def compare(spec_month: dict, ours: dict) -> dict:
    """{cell: {spec, ours, ok}} for the checked cells; not-built cells carry the spec value only."""
    out = {}
    for key, _ in CHECKED:
        want, got = spec_month[key], ours[key]
        out[key] = {"spec": want, "ours": got, "ok": want == got}
    for key, _ in NOT_BUILT:
        out[key] = {"spec": spec_month[key], "ours": None, "ok": None}
    return out


def run(months=MONTHS, log=print) -> dict:
    spec = json.loads(SPEC.read_text())
    tz, _ = build.load_reference(ROOT / "data" / "raw" / "ref")
    prior = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {"months": {}}
    result = {"months": prior.get("months", {})}
    for m in months:
        if not (ROOT / "data/raw/bts" / f"{m}.zip").exists() or not (ROOT / "data/raw/mkt" / f"{m}.zip").exists():
            log(f"{m}: raw zips missing, skipped")
            continue
        ours = compute_month(m, tz)
        cmp = compare(spec["months"][m], ours)
        ok = sum(1 for c in cmp.values() if c["ok"] is True)
        bad = [k for k, c in cmp.items() if c["ok"] is False]
        result["months"][m] = {"cells": cmp, "extra": {k: v for k, v in ours.items() if k not in cmp},
                               "checked": sum(1 for c in cmp.values() if c["ok"] is not None), "match": ok,
                               "mismatch": bad}
        log(f"{m}: {ok}/{result['months'][m]['checked']} cells match" + (f"; differ: {bad}" if bad else ""))
        del ours
        gc.collect()
        _write(result, spec)
    return result


def totals(result: dict, spec: dict) -> dict:
    ms = result["months"]
    ours = {k: sum(m["cells"][k]["ours"] for m in ms.values()) for k in ("legs", "cancelled", "diverted")}
    ours["flown"] = ours["legs"] - ours["cancelled"] - ours["diverted"]
    return {"months": len(ms), "ours": ours, "spec": spec["totals"] if len(ms) == 9 else None,
            "ok": ours == spec["totals"] if len(ms) == 9 else None}


def _write(result: dict, spec: dict) -> None:
    result["totals"] = totals(result, spec)
    result["source"] = "replicate/_raw/02-data.md section 9 (data/month_spec.json)"
    OUT_JSON.parent.mkdir(exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    OUT_MD.parent.mkdir(exist_ok=True)
    OUT_MD.write_text(render(result, spec), encoding="utf-8")


def _fmt(v):
    if isinstance(v, dict):
        return ", ".join(f"{k} {n}" for k, n in sorted(v.items())) or "none"
    return f"{v:,}" if isinstance(v, int) else str(v)


def render(result: dict, spec: dict) -> str:
    ms = result["months"]
    lab = dict(CHECKED + NOT_BUILT)
    out = ["# Month validation: spec vs ours", "", "<!-- Type: Reference -->", "",
           "- **Status:** Live", "- **Source of the spec values:** `replicate/_raw/02-data.md` section 9, "
           "pinned in `data/month_spec.json`", "- **Produced by:** `python -m tailchain.month_validation` "
           "(raw BTS zips through `build.read_legs`, `link_next_on_tail`, `load_marketing`, `hub_banks`)", "",
           "A check mark means our number equals the spec's. Registry, weather, FAA and store-bytes columns are "
           "\"not built\": no month store is built here, so they are shown with the spec value only.", "",
           "## Summary", "", "| Month | Cells matching | Cells differing |", "|---|---|---|"]
    for m, d in sorted(ms.items()):
        out.append(f"| {m} | {d['match']} of {d['checked']} | {', '.join(d['mismatch']) or 'none'} |")
    t = result["totals"]
    out += ["", "## Totals", ""]
    if t["spec"]:
        out += ["| Total | Spec | Ours | |", "|---|---|---|---|"]
        for k in ("legs", "cancelled", "diverted", "flown"):
            out.append(f"| {k} | {t['spec'][k]:,} | {t['ours'][k]:,} | {'✓' if t['spec'][k] == t['ours'][k] else '✗'} |")
    else:
        out.append(f"Only {t['months']} of 9 months computed so far; ours so far: {_fmt(t['ours'])}.")
    for m, d in sorted(ms.items()):
        out += ["", f"## {m}", "", "| Cell | Spec | Ours | |", "|---|---|---|---|"]
        for key, c in d["cells"].items():
            mark = "✓" if c["ok"] else ("✗" if c["ok"] is False else "not built")
            out.append(f"| {lab[key]} | {_fmt(c['spec'])} | {_fmt(c['ours']) if c['ours'] is not None else '-'} | {mark} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    months = (argv or sys.argv[1:]) or MONTHS
    run(months)
    return 0


if __name__ == "__main__":
    sys.exit(main())
