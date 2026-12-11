"""The Finnish rail adapter (17 section 4): Fintraffic Digitraffic trains + compositions -> generic jobs.
Source: Fintraffic / digitraffic.fi, licence CC BY 4.0."""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import math
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

from . import engine

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "finrail"
API = "https://rata.digitraffic.fi/api/v1"
HEADERS = {"Digitraffic-User": "tailchain-generic-adapter", "User-Agent": "tailchain-generic-adapter",
           "Accept-Encoding": "gzip"}
ATTRIBUTION = "Source: Fintraffic / digitraffic.fi, license CC 4.0 BY"
THRESHOLD, HEAVY, WINDOW, MIN_TURN_FALLBACK = 3, 20, 1440, 8
METADATA = ("stations", "cause-category-codes", "detailed-cause-category-codes", "third-cause-category-codes")

CATEGORY = {"H": "controllable", "J": "controllable", "K": "controllable", "V": "controllable", "M": "controllable",
            "L": "not_controllable", "P": "not_controllable", "R": "not_controllable", "S": "not_controllable",
            "T": "not_controllable", "O": "not_controllable", "I": "not_controllable", "A": "unknown", "X": "unknown"}
SPECIFIC = {"I4": "unknown", "L1": "unknown", "L6": "unknown", "L601": "inherited", "L602": "inherited",
            "L603": "inherited", "L604": "controllable", "L605": "controllable", "L606": "not_controllable",
            "L607": "not_controllable", "L608": "unknown", "A3": "unknown"}


def cause_class(code):
    for k in (code, code[:2], code[:1]):
        if k in SPECIFIC:
            return SPECIFIC[k]
    return CATEGORY.get(code[:1], "unknown")


# ---------------------------------------------------------------- fetch

def _get(path, timeout=60):
    req = urllib.request.Request(f"{API}{path}", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
    return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body


def week_days(start):
    d = dt.date.fromisoformat(start)
    return [(d + dt.timedelta(days=i)).isoformat() for i in range(7)]


def fetch(start, pause=1.0, force=False):
    """Sequential, polite: one request at a time with a pause, raw bodies cached as gzip under data/raw/finrail/."""
    RAW.mkdir(parents=True, exist_ok=True)
    plan = [(m, f"/metadata/{m}") for m in METADATA]
    for day in week_days(start):
        plan += [(f"trains-{day}", f"/trains/{day}"), (f"compositions-{day}", f"/compositions/{day}")]
    got = 0
    for name, path in plan:
        out = RAW / f"{name}.json.gz"
        if out.exists() and not force:
            continue
        for attempt in range(3):
            try:
                body = _get(path)
                json.loads(body)
                break
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                print(f"  {path}: {e}; retry", file=sys.stderr)
                time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit(f"could not fetch {path}")
        out.write_bytes(gzip.compress(body, mtime=0))
        got += 1
        print(f"  {path} -> {out.name} ({len(body):,} bytes)", file=sys.stderr)
        time.sleep(pause)
    return got


def read(name):
    return json.loads(gzip.decompress((RAW / f"{name}.json.gz").read_bytes()))


# ---------------------------------------------------------------- mapping

def code_of(c):
    return c.get("thirdCategoryCode") or c.get("detailedCategoryCode") or c["categoryCode"]


def _delay(r):
    return r.get("differenceInMinutes") if r.get("actualTime") else None


def _t(s):
    return s.replace("Z", "")[:19] if s else None


def _row_key(r):
    return (r["stationShortCode"], r["type"], r["scheduledTime"])


def jobs_from(trains, compositions, stats):
    by_train = {(t["departureDate"], t["trainNumber"]): t for t in trains}
    jobs = []
    for comp in compositions:
        t = by_train.get((comp["departureDate"], comp["trainNumber"]))
        if t is None:
            stats["compositions_without_train"] += 1
            continue
        rows = t["timeTableRows"]
        index = {}
        for n, r in enumerate(rows):
            index.setdefault(_row_key(r), n)
        for sec in comp.get("journeySections", []):
            b, e = sec["beginTimeTableRow"], sec["endTimeTableRow"]
            i, k = index.get(_row_key(b)), index.get(_row_key(e))
            if i is None or k is None or k <= i:
                stats["sections_unmatched"] += 1
                continue
            vehicles = sorted({str(x["vehicleNumber"]) for x in sec.get("locomotives", []) if x.get("vehicleNumber")})
            sub = rows[i:k + 1]
            causes, base = Counter(), 0
            for n, r in enumerate(sub):
                d = _delay(r)
                codes = [code_of(c) for c in r.get("causes", []) if c["categoryCode"] != "E"]
                if d is not None:
                    base = min(base, d) if n else base
                    if codes and d - base > 0:
                        for c in codes:
                            causes[c] += (d - base) / len(codes)
                    if codes or n == 0:
                        base = d
            causes = {c: round(m) for c, m in causes.items() if round(m) > 0}   # Python round: half to even
            first, last = sub[0], sub[-1]
            cancelled = bool(t.get("cancelled") or first.get("cancelled") or last.get("cancelled"))
            cancel_cause = None
            if cancelled:
                for r in (first, last):
                    own = [code_of(c) for c in r.get("causes", []) if c["categoryCode"] != "E"]
                    if own:
                        cancel_cause = own[0]
                        break
            line = t.get("commuterLineID") or t["trainType"]
            jobs.append({
                "id": f"{t['departureDate']}:{t['trainNumber']}:{first['stationShortCode']}",
                "label": f"{line} {t['trainNumber']} {first['stationShortCode']}→{last['stationShortCode']}",
                "category": t.get("trainCategory"), "resources": vehicles,
                "location_from": first["stationShortCode"], "location_to": last["stationShortCode"],
                "sched_start": _t(first["scheduledTime"]), "sched_end": _t(last["scheduledTime"]),
                "start": _t(first.get("actualTime")), "end": _t(last.get("actualTime")),
                "start_delay_min": _delay(first), "delay_min": None if cancelled else _delay(last),
                "cancelled": cancelled, "cancel_cause": cancel_cause, "causes": causes,
                "coded_rows": sum(1 for r in sub for c in r.get("causes", []) if c["categoryCode"] != "E")})
    return jobs


def label_lists(cat, det, third):
    out = {}
    for r in cat:
        out[r["categoryCode"]] = r.get("categoryName")
    for r in det:
        out[r["detailedCategoryCode"]] = r.get("detailedCategoryName")
    for r in third:
        out[r["thirdCategoryCode"]] = r.get("thirdCategoryName")
    return out


def map_week(start, stats=None):
    """The mapped week {domain, causes, locations, jobs, links} without the min-turn learning (see build)."""
    stats = Counter() if stats is None else stats
    trains, comps = [], []
    for day in week_days(start):
        trains += read(f"trains-{day}")
        comps += read(f"compositions-{day}")
    stats["trains"] = len(trains)
    jobs = jobs_from(trains, comps, stats)
    ids = Counter(j["id"] for j in jobs)
    stats["jobs_dropped_duplicate_id"] = sum(1 for j in jobs if ids[j["id"]] > 1)
    jobs = [j for j in jobs if ids[j["id"]] == 1]
    return trains, comps, jobs


def build(start, out=None):
    stats = Counter()
    trains, comps, jobs = map_week(start, stats)
    labels = label_lists(read("cause-category-codes"), read("detailed-cause-category-codes"),
                         read("third-cause-category-codes"))
    used = sorted({c for j in jobs for c in j["causes"]} | {j["cancel_cause"] for j in jobs if j["cancel_cause"]})
    causes = [{"code": c, "class": cause_class(c), "label": labels.get(c) or c, "rank": i} for i, c in enumerate(used)]
    stations = read("stations")
    used_locs = sorted({j[k] for j in jobs for k in ("location_from", "location_to")})
    by_code = {s["stationShortCode"]: s for s in stations}
    locations = [{"id": c, "name": by_code.get(c, {}).get("stationName"), "lat": by_code.get(c, {}).get("latitude"),
                  "lon": by_code.get(c, {}).get("longitude")} for c in used_locs]
    links, dropped = engine.link(jobs, lambda b: 0)
    by_id = {j["id"]: j for j in jobs}
    turns = []
    for l in links:
        a, b = by_id[l["a"]], by_id[l["b"]]
        if a["end"] and b["start"] and a["delay_min"] is not None and a["delay_min"] >= THRESHOLD \
                and b["start_delay_min"] is not None and b["start_delay_min"] > 0:
            turns.append(engine.mins(a["end"], b["start"]))
    min_turn = round(statistics.median(turns)) if turns else MIN_TURN_FALLBACK
    for l in links:
        l["slack_min"] = l["gap_min"] - min_turn
    domain = {"name": "finrail-digitraffic", "threshold": THRESHOLD, "heavy": HEAVY, "window": WINDOW,
              "source": f"Fintraffic / digitraffic.fi trains + compositions, departure dates {start} + 6 days",
              "licence": "CC BY 4.0, Source: Fintraffic / digitraffic.fi",
              "notes": f"slack_min = scheduled gap - {min_turn} min: the median binding unit turn of this week"}
    path = out or ROOT / "bundles" / "generic" / f"finrail-{start}.rl"
    counts = engine.write_store(path, domain, causes, locations, jobs, links, "unit")
    stats.update(links_dropped=dropped, min_turn_samples=len(turns))
    return {"week": start, "path": str(path), "min_turn": min_turn, "stats": dict(stats), "store_rows": counts,
            "trains": trains, "jobs": jobs, "links": links, "causes": causes, "locations": locations,
            "domain": {**domain, "min_turn": min_turn}, "turns": sorted(turns)}


INHERITED = """MATCH (j:Job)-[c:CAUSE]->(:CauseClass {class: 'inherited'})
WHERE NOT j.cancelled AND j.delay_min >= $t AND j.resource IS NOT NULL
WITH j, sum(c.minutes) AS coded WHERE coded >= $t
OPTIONAL MATCH (j)<-[r:NEXT_ON_RESOURCE]-(a:Job)
RETURN j.id AS id, coded, max(a.delay_min - CASE WHEN r.slack_min > 0 THEN r.slack_min ELSE 0 END) AS passed"""


def analyse(res, example):
    """Coverage numbers, the report on the store, and the inherited check."""
    jobs, trains = res["jobs"], res["trains"]
    late = [j for j in jobs if not j["cancelled"] and (j["delay_min"] or 0) >= THRESHOLD]
    cov = {"trains": len(trains), "jobs": len(jobs), "jobs_with_unit": sum(1 for j in jobs if j["resources"]),
           "units": len({r for j in jobs for r in j["resources"]}), "links": len(res["links"]),
           "multi_inbound_jobs": sum(1 for n in Counter(l["b"] for l in res["links"]).values() if n > 1),
           "late_jobs": len(late), "late_with_coded_row": sum(1 for j in late if j["coded_rows"] > 0),
           "late_with_no_unit": sum(1 for j in late if not j["resources"]),
           "cancelled": sum(1 for j in jobs if j["cancelled"]),
           "cancelled_with_cause": sum(1 for j in jobs if j["cancelled"] and j["cancel_cause"]),
           "cause_minutes_by_class": dict(Counter(
               {k: sum(m for j in jobs for c, m in j["causes"].items() if cause_class(c) == k)
                for k in engine.CLASSES}))}
    t = res["turns"]
    if t:
        rank = lambda p: t[math.ceil(p * len(t)) - 1]    # nearest rank
        cov["min_turn"] = {"median": res["min_turn"], "n": len(t), "p10": rank(0.1), "p90": rank(0.9)}
    db = engine.connect(res["path"])
    try:
        rep = engine.report(db, example)
        cur = db.cursor()
        cur.execute(INHERITED, {"t": THRESHOLD})
        inh = cur.fetchall()
        walked = equal = 0
        diffs = []
        for r in inh:
            w = engine.why(db, r["id"])
            if (w.get("hops") or 0) >= 1:
                walked += 1
                diffs.append(abs(r["coded"] - r["passed"]))
                equal += r["coded"] == r["passed"]
        cov["inherited_check"] = {"late_jobs_with_unit_coded_inherited": len(inh), "walk_finds_earlier_job": walked,
                                  "minutes_equal": equal,
                                  "median_abs_difference": statistics.median(diffs) if diffs else None}
        w = rep["example"]["why"]
        lines = [engine.format_why(w), engine.format_blast(rep["example"]["blast"], rep["example"]["blast_from"])]
    finally:
        db.close()
    return cov, rep, lines


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m generic.finrail")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("fetch", "build"):
        p = sub.add_parser(n)
        p.add_argument("--week", required=True, help="first departure date, YYYY-MM-DD")
        if n == "fetch":
            p.add_argument("--force", action="store_true")
        else:
            p.add_argument("--example", help="job id for the why/blast example")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        print(f"fetched {fetch(a.week, force=a.force)} new file(s) into {RAW}")
        return 0
    res = build(a.week)
    example = a.example or f"{week_days(a.week)[4]}:9864:LH"
    cov, rep, lines = analyse(res, example)
    out = ROOT / "generic" / "results" / f"finrail-{a.week}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"week": a.week, "min_turn": res["min_turn"], "stats": res["stats"],
                               "coverage": cov, "store_rows": res["store_rows"], "decisions": rep["decisions"],
                               "rules": rep["rules"], "cascade": rep["cascade"], "example_lines": lines,
                               "attribution": ATTRIBUTION}, indent=1, default=str))
    print(json.dumps({"coverage": cov, "store_rows": res["store_rows"], "decisions": rep["decisions"],
                      "rules": rep["rules"], "stats": res["stats"]}, indent=1, default=str))
    print(engine.format_cascade(rep["cascade"]))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
