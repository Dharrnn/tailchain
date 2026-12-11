"""Write the rail page's recorded-week files from data/raw/finrail/ (needs `python -m generic.finrail fetch`):
  web/rail/data/finrail-<week>.json.gz   the week mapped by the Python adapter, min turn fixed at 8
  web/rail/data/cause-codes.json         the three Digitraffic code lists as recorded
  web/rail/queries/*.cypher              byte copies of generic/queries (the page runs them unchanged)
  tests/web/fixtures/rail-parity.json    the fixture's expected jobs/links and the week's canonical SHA-256
and, once, generic/fixtures/finrail-tiny.json (4 trains of 2026-12-04, unused fields removed).
Source: Fintraffic / digitraffic.fi, license CC 4.0 BY."""
import gzip
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from generic import engine, finrail  # noqa: E402

WEEK = "2026-11-30"
MIN_TURN = 8
FIXTURE = ROOT / "generic" / "fixtures" / "finrail-tiny.json"
FIXTURE_TRAINS = (9729, 9852, 9863, 9864)
FIXTURE_DAY = "2026-12-04"


def canonical(jobs, links):
    body = {"jobs": sorted(jobs, key=lambda j: j["id"]), "links": sorted(links, key=lambda l: (l["a"], l["b"]))}
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def sha(jobs, links):
    return hashlib.sha256(canonical(jobs, links).encode("utf-8")).hexdigest()


def slim_row(r):
    out = {k: r[k] for k in ("type", "scheduledTime", "stationShortCode") if k in r}
    for k in ("actualTime", "differenceInMinutes", "cancelled"):
        if k in r:
            out[k] = r[k]
    if r.get("causes"):
        out["causes"] = [{k: c[k] for k in ("categoryCode", "detailedCategoryCode", "thirdCategoryCode") if k in c}
                         for c in r["causes"]]
    return out


def make_fixture():
    trains = [t for t in finrail.read(f"trains-{FIXTURE_DAY}") if t["trainNumber"] in FIXTURE_TRAINS]
    comps = [c for c in finrail.read(f"compositions-{FIXTURE_DAY}") if c["trainNumber"] in FIXTURE_TRAINS]
    key = lambda x: FIXTURE_TRAINS.index(x["trainNumber"])
    trains = [{**{k: t[k] for k in ("departureDate", "trainNumber", "trainType", "trainCategory", "commuterLineID",
                                    "runningCurrently", "cancelled") if k in t},
               "timeTableRows": [slim_row(r) for r in t["timeTableRows"]]} for t in sorted(trains, key=key)]
    comps = [{"departureDate": c["departureDate"], "trainNumber": c["trainNumber"],
              "journeySections": [{"beginTimeTableRow": {k: s["beginTimeTableRow"][k] for k in
                                                         ("scheduledTime", "stationShortCode", "type")},
                                   "endTimeTableRow": {k: s["endTimeTableRow"][k] for k in
                                                       ("scheduledTime", "stationShortCode", "type")},
                                   "locomotives": [{"vehicleNumber": x["vehicleNumber"]}
                                                   for x in s.get("locomotives", [])]}
                                  for s in c["journeySections"]]} for c in sorted(comps, key=key)]
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps({"source": finrail.ATTRIBUTION, "trains": trains, "compositions": comps},
                                  ensure_ascii=False, separators=(",", ":")))


def main():
    out = ROOT / "web" / "rail"
    (out / "data").mkdir(parents=True, exist_ok=True)
    if not FIXTURE.exists():
        make_fixture()
    trains, comps, jobs = finrail.map_week(WEEK)
    links, _ = engine.link(jobs, lambda b: 0)
    for l in links:
        l["slack_min"] = l["gap_min"] - MIN_TURN
    res = finrail.build(WEEK, out=ROOT / "bundles" / "generic" / f"finrail-{WEEK}.rl")
    assert res["min_turn"] == MIN_TURN and len(res["links"]) == len(links)
    week = {"domain": res["domain"], "causes": res["causes"], "locations": res["locations"], "jobs": res["jobs"],
            "links": res["links"]}
    raw = json.dumps(week, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    (out / "data" / f"finrail-{WEEK}.json.gz").write_bytes(gzip.compress(raw, mtime=0))
    lists = {n: finrail.read(n) for n in ("cause-category-codes", "detailed-cause-category-codes",
                                          "third-cause-category-codes")}
    (out / "data" / "cause-codes.json").write_text(json.dumps(lists, ensure_ascii=False, separators=(",", ":")))
    for q in (ROOT / "generic" / "queries").glob("*.cypher"):
        shutil.copyfile(q, out / "queries" / q.name)
    # the fixture's expected mapping, through the same Python functions
    fx = json.loads(FIXTURE.read_text())
    fjobs = finrail.jobs_from(fx["trains"], fx["compositions"], Counter())
    flinks, _ = engine.link(fjobs, lambda b: 0)
    for l in flinks:
        l["slack_min"] = l["gap_min"] - MIN_TURN
    parity = {"fixture": {"jobs": sorted(fjobs, key=lambda j: j["id"]), "links": flinks, "min_turn": MIN_TURN},
              "week": {"jobs": len(res["jobs"]), "links": len(res["links"]), "min_turn": MIN_TURN,
                       "sha256": sha(res["jobs"], res["links"])}}
    p = ROOT / "tests" / "web" / "fixtures" / "rail-parity.json"
    p.write_text(json.dumps(parity, ensure_ascii=False, indent=1, sort_keys=True))
    print(json.dumps({"week": parity["week"], "fixture_jobs": len(fjobs), "fixture_links": len(flinks),
                      "json_gz_bytes": (out / "data" / f"finrail-{WEEK}.json.gz").stat().st_size}))


if __name__ == "__main__":
    main()
