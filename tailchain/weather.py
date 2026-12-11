"""Hourly airport weather (IEM ASOS): station map, download, WeatherHour rows."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "tailchain-data-builder/0.1"
MAX_DOWNLOAD = 200 << 20
IEM_BASE = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
OA_COUNTRIES = {"US", "PR", "VI", "GU", "MP", "AS"}
CATEGORY_RANK = {"LIFR": 0, "IFR": 1, "MVFR": 2, "VFR": 3}


def iem_stations(codes, airports_csv) -> dict[str, str]:
    """BTS code -> IEM station id (OurAirports gps_code, K stripped for 4-letter K ids)."""
    gps: dict[str, str] = {}
    with open(airports_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            iata, g = r.get("iata_code", ""), r.get("gps_code", "")
            if iata and g and r.get("iso_country") in OA_COUNTRIES and iata not in gps:
                gps[iata] = g
    out = {}
    for c in codes:
        g = gps.get(c)
        if not g:
            out[c] = c
        elif len(g) == 4 and g.startswith("K"):
            out[c] = g[1:]
        else:
            out[c] = g
    return out


def write_stations(stations: dict[str, str], path) -> None:
    Path(path).write_text(json.dumps(stations, indent=1, sort_keys=True) + "\n")


def _iem_url(month: str, stations) -> str:
    first = dt.date.fromisoformat(month + "-01")
    nxt = (first.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    q = [("data", d) for d in ("sknt", "gust", "vsby")]
    q += [("data", f"skyc{i}") for i in range(1, 5)]
    q += [("data", f"skyl{i}") for i in range(1, 5)]
    q += [("data", "wxcodes")]
    q += [("station", s) for s in sorted(set(stations))]
    q += [
        ("sts", f"{first - dt.timedelta(days=1)}T00:00Z"),
        ("ets", f"{nxt + dt.timedelta(days=1)}T00:00Z"),
        ("tz", "Etc/UTC"),
        ("format", "onlycomma"),
        ("missing", "empty"),
        ("report_type", "3"),
        ("report_type", "4"),
    ]
    return IEM_BASE + "?" + urllib.parse.urlencode(q)


def download(month: str, stations_path="data/iem_stations.json", dest_dir="data/raw/wx") -> Path:
    stations = json.loads(Path(stations_path).read_text())
    url = _iem_url(month, stations.values())
    dest = Path(dest_dir) / f"{month}.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=600) as resp, open(part, "wb") as out:
                    total = 0
                    while chunk := resp.read(1 << 20):
                        total += len(chunk)
                        if total > MAX_DOWNLOAD:
                            raise RuntimeError(f"{url}: over {MAX_DOWNLOAD} bytes")
                        out.write(chunk)
                os.replace(part, dest)
                return dest
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and attempt < 3:
                    time.sleep(30 * (attempt + 1))
                    continue
                raise
    finally:
        part.unlink(missing_ok=True)
    raise RuntimeError("unreachable")


def _num(v):
    if v is None or v == "" or v == "M":
        return None
    try:
        x = float(v)
    except ValueError:
        return None
    return int(x) if x == int(x) else x


def obs_ceiling(row) -> int | None:
    best = None
    for i in range(1, 5):
        if row.get(f"skyc{i}", "") in ("BKN", "OVC", "VV"):
            h = _num(row.get(f"skyl{i}"))
            if h is not None and (best is None or h < best):
                best = h
    return best


def flight_category(ceiling, vis, has_sky=True) -> str | None:
    if not has_sky and vis is None and ceiling is None:
        return None
    if ceiling is None and vis is None and not has_sky:
        return None
    if (ceiling is not None and ceiling < 500) or (vis is not None and vis < 1):
        return "LIFR"
    if (ceiling is not None and ceiling < 1000) or (vis is not None and vis < 3):
        return "IFR"
    if (ceiling is not None and ceiling <= 3000) or (vis is not None and vis <= 5):
        return "MVFR"
    return "VFR"


def load_weather(csv_path, stations: dict[str, str] | None = None) -> list[dict]:
    """IEM CSV -> WeatherHour rows, one per (airport, UTC hour)."""
    if stations is None:
        stations = json.loads(Path("data/iem_stations.json").read_text())
    by_station: dict[str, list[str]] = {}
    for code, sid in stations.items():
        by_station.setdefault(sid, []).append(code)
    hours: dict[str, dict] = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            codes = by_station.get(r.get("station", ""))
            valid = r.get("valid", "")
            if not codes or len(valid) < 13:
                continue
            hour = valid[:10] + "T" + valid[11:13]
            vis, wind, gust = _num(r.get("vsby")), _num(r.get("sknt")), _num(r.get("gust"))
            ceil = obs_ceiling(r)
            has_sky = any(r.get(f"skyc{i}", "") for i in range(1, 5))
            cat = flight_category(ceil, vis, has_sky)
            toks = (r.get("wxcodes") or "").split()
            for code in codes:
                hid = f"{code}:{hour}"
                h = hours.get(hid)
                if h is None:
                    h = hours[hid] = {
                        "id": hid, "airport": code, "hour_utc": hour + ":00:00", "obs": 0,
                        "vis_sm": None, "ceiling_ft": None, "wind_kt": None, "gust_kt": None,
                        "_wx": [], "flight_cat": None,
                    }
                h["obs"] += 1
                for key, v, fn in (("vis_sm", vis, min), ("ceiling_ft", ceil, min),
                                   ("wind_kt", wind, max), ("gust_kt", gust, max)):
                    if v is not None:
                        h[key] = v if h[key] is None else fn(h[key], v)
                for t in toks:
                    if t not in h["_wx"]:
                        h["_wx"].append(t)
                if cat and (h["flight_cat"] is None
                            or CATEGORY_RANK[cat] < CATEGORY_RANK[h["flight_cat"]]):
                    h["flight_cat"] = cat
    rows = []
    for h in hours.values():
        h["wx"] = " ".join(h.pop("_wx"))
        rows.append(h)
    rows.sort(key=lambda h: h["id"])
    return rows


def subset_dims(rows: list[dict], legs: list[dict]) -> dict:
    """Keep only hours that demo legs link to; return weather rows plus the three link lists."""
    by_id = {r["id"]: r for r in rows}
    dep, arr, used = [], [], set()
    for leg in legs:
        d = f"{leg['origin']}:{leg['sched_dep_utc'][:13]}"
        a = f"{leg['dest']}:{leg['sched_arr_utc'][:13]}"
        if d in by_id:
            dep.append([leg["id"], d]); used.add(d)
        if a in by_id:
            arr.append([leg["id"], a]); used.add(a)
    kept = [by_id[i] for i in sorted(used)]
    return {
        "weather": kept,
        "dep_weather": dep,
        "arr_weather": arr,
        "has_weather": [[r["airport"], r["id"]] for r in kept],
    }
