"""BTS rows -> legs -> a Relate graph store (design notes 02-data.md §4-§8, 03-graph-model.md, 04-build-pipeline.md)."""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

GAP_MIN, GAP_MAX = -30, 1440
TZ_FALLBACK = {"PBI": "America/New_York"}
RANK = {"large_airport": 3, "medium_airport": 2, "small_airport": 1}
CAUSE_COLS = (("LateAircraftDelay", "late_aircraft_min"), ("CarrierDelay", "carrier_min"),
              ("WeatherDelay", "weather_min"), ("NASDelay", "nas_min"), ("SecurityDelay", "security_min"))
ISO = "%Y-%m-%dT%H:%M:%S"
UTC = ZoneInfo("UTC")
_zones: dict[str, ZoneInfo] = {}


def zone(name: str) -> ZoneInfo:
    if name not in _zones:
        _zones[name] = ZoneInfo(name)
    return _zones[name]


def iso(t: dt.datetime) -> str:
    return t.strftime(ISO)


def _hhmm(v):
    """HHMM text -> minutes after local midnight; '2400' -> 1440, '600.00' -> 360, '' -> None."""
    if v is None or str(v).strip() == "":
        return None
    n = int(float(v))
    return (n // 100) * 60 + n % 100


def _int(v):
    return None if v is None or str(v).strip() == "" else int(round(float(v)))


def local_to_utc(day: dt.date, minutes: int, tz: str) -> dt.datetime:
    """Local clock (day midnight + minutes, fold 0) in tz -> naive UTC."""
    local = dt.datetime.combine(day, dt.time()) + dt.timedelta(minutes=minutes)
    return local.replace(tzinfo=zone(tz), fold=0).astimezone(UTC).replace(tzinfo=None)


def nearest_clock(day: dt.date, minutes: int, tz: str, target: dt.datetime) -> dt.datetime:
    """The UTC instant whose local clock reads `minutes`, on day-1/day/day+1, nearest to target."""
    cands = [local_to_utc(day + dt.timedelta(days=o), minutes, tz) for o in (-1, 0, 1)]
    return min(cands, key=lambda t: abs((t - target).total_seconds()))


# ---------------------------------------------------------------- reference data (§5)

def load_reference(ref_dir: Path):
    """(tz by IATA, airport info by IATA) from mwgg airports.json and OurAirports airports.csv."""
    tz: dict[str, str] = {}
    us: dict[str, bool] = {}
    for rec in json.loads((ref_dir / "airports-tz.json").read_text()).values():
        code = (rec.get("iata") or "").strip()
        if not code or not rec.get("tz"):
            continue
        is_us = rec.get("country") == "US"
        if code not in tz or (is_us and not us[code]):
            tz[code], us[code] = rec["tz"], is_us
    for k, v in TZ_FALLBACK.items():
        tz.setdefault(k, v)
    info: dict[str, dict] = {}
    best: dict[str, tuple] = {}
    with open(ref_dir / "airports.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            code = (r.get("iata_code") or "").strip()
            if not code or not r.get("latitude_deg"):
                continue
            score = (r.get("iso_country") == "US", RANK.get(r.get("type"), 0))
            if code in best and score <= best[code]:
                continue
            best[code] = score
            info[code] = {"name": r["name"], "lat": float(r["latitude_deg"]), "lon": float(r["longitude_deg"]),
                          "gps_code": r.get("gps_code") or None, "country": r.get("iso_country")}
    return tz, info


def load_carriers(path: Path) -> dict[str, str]:
    out = {}
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            out[r["Code"]] = r["Description"]
    return out


# ---------------------------------------------------------------- legs (§4)

def _csv_rows(zip_path: Path):
    with zipfile.ZipFile(zip_path) as z:
        members = [m for m in z.infolist() if m.filename.lower().endswith(".csv")]
        if len(members) != 1 or members[0].file_size >= 2 << 30:
            raise ValueError(f"{zip_path}: expected exactly one .csv member under 2 GiB")
        with z.open(members[0]) as raw:
            yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"))


def parse_leg(r: dict, tz: dict[str, str], stats: Counter):
    """One BTS reporting-carrier row -> a leg dict, or None (reason counted in stats)."""
    o, d = r["Origin"], r["Dest"]
    if o not in tz or d not in tz:
        stats["unknown_airport_tz"] += 1
        return None
    carrier, flight = r["IATA_CODE_Reporting_Airline"].strip(), r["Flight_Number_Reporting_Airline"].strip()
    if not carrier or not flight:
        stats["no_carrier_or_flight"] += 1
        return None
    try:
        day = dt.date.fromisoformat(r["FlightDate"])
    except ValueError:
        stats["bad_flight_date"] += 1
        return None
    crs_dep, elapsed = _hhmm(r["CRSDepTime"]), _int(r["CRSElapsedTime"])
    if crs_dep is None or elapsed is None:
        stats["no_schedule"] += 1
        return None
    flight = str(int(float(flight)))
    sched_dep = local_to_utc(day, crs_dep, tz[o])
    sched_arr = sched_dep + dt.timedelta(minutes=elapsed)
    cancelled = _int(r["Cancelled"]) == 1
    diverted = _int(r["Diverted"]) == 1
    leg = {"id": f"{day.isoformat()}:{carrier}:{flight}:{o}", "date": day.isoformat(), "carrier": carrier,
           "flight": flight, "origin": o, "dest": d, "tail": (r["Tail_Number"] or "").strip() or None,
           "sched_dep_utc": iso(sched_dep), "sched_arr_utc": iso(sched_arr), "cancelled": cancelled,
           "diverted": diverted, "cancel_code": None, "dep_utc": None, "arr_utc": None, "dep_delay": None,
           "arr_delay": None, **{k: None for _, k in CAUSE_COLS}}
    crs_arr = _hhmm(r["CRSArrTime"])
    if crs_arr is not None:
        shown = sched_arr.replace(tzinfo=UTC).astimezone(zone(tz[d]))
        diff = abs((shown.hour * 60 + shown.minute) - (crs_arr % 1440))
        if min(diff, 1440 - diff) > 1:
            stats["sched_arr_clock_mismatch"] += 1
    if cancelled:
        leg["cancel_code"] = (r["CancellationCode"] or "").strip() or None
        return leg
    leg["dep_delay"] = _int(r["DepDelay"])
    dep_t = _hhmm(r["DepTime"])
    if dep_t is not None and leg["dep_delay"] is not None:
        dep = nearest_clock(day, dep_t, tz[o], sched_dep + dt.timedelta(minutes=leg["dep_delay"]))
        leg["dep_utc"] = iso(dep)
        if abs((dep - sched_dep).total_seconds() / 60 - leg["dep_delay"]) > 1:
            stats["delay_vs_utc_mismatch"] += 1
    for col, key in CAUSE_COLS:
        leg[key] = _int(r[col])
    if not diverted:
        leg["arr_delay"] = _int(r["ArrDelay"])
        arr_t = _hhmm(r["ArrTime"])
        if arr_t is not None and leg["arr_delay"] is not None:
            arr = nearest_clock(day, arr_t, tz[d], sched_arr + dt.timedelta(minutes=leg["arr_delay"]))
            leg["arr_utc"] = iso(arr)
    return leg


def read_legs(zip_path: Path, tz: dict[str, str], dates: set[str] | None = None):
    """Legs of one BTS month zip (optionally only some FlightDates), airport side info, stats."""
    stats, legs, seen, airports = Counter(), [], set(), {}
    for r in _csv_rows(zip_path):
        if dates is not None and r["FlightDate"] not in dates:
            continue
        leg = parse_leg(r, tz, stats)
        if leg is None:
            continue
        if leg["id"] in seen:
            stats["duplicate_leg_id"] += 1
            continue
        seen.add(leg["id"])
        legs.append(leg)
        for code, st, city in ((r["Origin"], r["OriginState"], r["OriginCityName"]),
                               (r["Dest"], r["DestState"], r["DestCityName"])):
            airports.setdefault(code, {"state": st, "city": city})
    return legs, airports, stats


# ---------------------------------------------------------------- rotation (§8)

def _m(s: str) -> float:
    return dt.datetime.strptime(s, ISO).replace(tzinfo=dt.timezone.utc).timestamp() / 60


def link_next_on_tail(legs, stats: Counter | None = None):
    """[(prev_id, next_id, gap_min)] for consecutive legs of a tail (02 §8)."""
    stats = stats if stats is not None else Counter()
    by_tail = defaultdict(list)
    for leg in legs:
        if leg["tail"]:
            by_tail[leg["tail"]].append(leg)
    links = []
    for seq in by_tail.values():
        seq.sort(key=lambda l: (l["sched_dep_utc"], l["id"]))
        for p, n in zip(seq, seq[1:]):
            if p["dest"] != n["origin"]:
                stats["station_mismatch"] += 1
                continue
            gap = round(_m(n["sched_dep_utc"]) - _m(p["sched_arr_utc"]))
            if not GAP_MIN <= gap <= GAP_MAX:
                stats["gap_out_of_range"] += 1
                continue
            links.append((p["id"], n["id"], gap))
    return links


# ---------------------------------------------------------------- marketing carrier and hub banks (02 §5)

HUB_MIN_DEPS_PER_DAY, WAVE_GAP_MIN, WAVE_SPAN_MIN = 50, 20, 60
CONNECT_MIN, CONNECT_MAX = 30, 150


def load_marketing(zip_path: Path, legs_by_id: dict, dates: set[str] | None = None, stats: Counter | None = None):
    """{leg id: (marketing carrier, marketing flight)} from the BTS marketing-carrier file."""
    stats = stats if stats is not None else Counter()
    out = {}
    for r in _csv_rows(zip_path):
        if dates is not None and r["FlightDate"] not in dates:
            continue
        if (r.get("Duplicate") or "").strip() == "Y":
            stats["duplicate_skipped"] += 1
            continue
        try:
            op_flight = str(int(float(r["Flight_Number_Operating_Airline"])))
            mk_flight = int(float(r["Flight_Number_Marketing_Airline"]))
        except (TypeError, ValueError):
            stats["no_flight_number"] += 1
            continue
        lid = f"{r['FlightDate']}:{r['IATA_Code_Operating_Airline'].strip()}:{op_flight}:{r['Origin']}"
        leg = legs_by_id.get(lid)
        if leg is None:
            stats["no_leg"] += 1
            continue
        if r["Dest"] != leg["dest"]:
            stats["dest_mismatch"] += 1
            continue
        if lid in out:
            stats["second_row_for_leg"] += 1
            continue
        if (r["Tail_Number"] or "").strip() != (leg["tail"] or ""):
            stats["tail_mismatch"] += 1
        stats["matched"] += 1
        out[lid] = (r["Marketing_Airline_Network"].strip(), mk_flight)
    return out


def hub_banks(legs, marketed: dict, tz: dict[str, str]):
    """(banks, departs_in {leg: bank}, arrives_in {leg: bank}) per 02 §5 'Hub banks'."""
    import bisect
    deps = defaultdict(list)
    dates = {l["date"] for l in legs}
    for l in legs:
        m = marketed.get(l["id"])
        if m:
            deps[(m[0], l["origin"])].append(l)
    hubs = {k: v for k, v in deps.items() if len(v) / max(1, len(dates)) >= HUB_MIN_DEPS_PER_DAY}
    banks, departs_in = [], {}
    by_hub = {}
    for (carrier, airport), ls in sorted(hubs.items()):
        ls.sort(key=lambda l: (l["sched_dep_utc"], l["id"]))
        waves = []
        for l in ls:
            t = _m(l["sched_dep_utc"])
            local_date = l["date"]
            if (not waves or local_date != waves[-1]["date"] or t - waves[-1]["last"] > WAVE_GAP_MIN
                    or t - waves[-1]["first"] > WAVE_SPAN_MIN):
                waves.append({"date": local_date, "first": t, "last": t, "legs": [l]})
            else:
                waves[-1]["last"] = t
                waves[-1]["legs"].append(l)
        seq_by_date = Counter()
        hub_list = []
        for w in waves:
            seq_by_date[w["date"]] += 1
            bid = f"{carrier}:{airport}:{w['date']}:{seq_by_date[w['date']]:02d}"
            b = {"id": bid, "carrier": carrier, "airport": airport, "date": w["date"], "seq": seq_by_date[w["date"]],
                 "dep_first_utc": w["legs"][0]["sched_dep_utc"], "dep_last_utc": w["legs"][-1]["sched_dep_utc"],
                 "departures": len(w["legs"]), "arrivals": 0}
            banks.append(b)
            hub_list.append(b)
            for l in w["legs"]:
                departs_in[l["id"]] = bid
        hub_list.sort(key=lambda b: (b["dep_last_utc"], b["id"]))
        by_hub[(carrier, airport)] = hub_list
    arrives_in = {}
    bank_by_id = {b["id"]: b for b in banks}
    lasts = {k: [_m(b["dep_last_utc"]) for b in v] for k, v in by_hub.items()}
    for l in legs:
        m = marketed.get(l["id"])
        if not m or (m[0], l["dest"]) not in by_hub:
            continue
        arr = _m(l["sched_arr_utc"])
        hub = by_hub[(m[0], l["dest"])]
        i = bisect.bisect_left(lasts[(m[0], l["dest"])], arr + CONNECT_MIN)
        if i < len(hub) and _m(hub[i]["dep_first_utc"]) <= arr + CONNECT_MAX:
            arrives_in[l["id"]] = hub[i]["id"]
            bank_by_id[hub[i]["id"]]["arrivals"] += 1
    return banks, departs_in, arrives_in
