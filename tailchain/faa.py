"""FAA ATCSCC ground stop / ground delay program data for the demo days.

Implements replicate/_raw/02-data.md section 5 (ARTCC per airport) and
section 7 (crawl, parse, link_programs, resolve_scope, UNDER_ADVISORY,
WAITED_DURING, faa_dims).  `python -m tailchain.faa` writes
data/derived/faa_demo.json.
"""
import bisect
import csv
import datetime as dt
import hashlib
import html
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_FAA = ROOT / "data" / "raw" / "faa"
AIRPORTS_CSV = ROOT / "data" / "raw" / "ref" / "airports.csv"
NASR_ZIP = ROOT / "data" / "raw" / "ref" / "nasr_apt_2026-11-26.zip"
LEGS = ROOT / "data" / "derived" / "legs_sep17_24.jsonl"
OUT = ROOT / "data" / "derived" / "faa_demo.json"

UA = "tailchain-data-builder/0.1"
FAA_PAUSE_S = 2
EARTH_NM = 3440.065
CRAWL_DAYS = [f"2026-09-{d}" for d in range(17, 24)]
STORE_DATES = [f"2026-09-{d}" for d in range(19, 24)]
# the spec's demo bundle holds the legs of 19..22 (75,447) plus one on the 23rd
LEG_DATES = [f"2026-09-{d}" for d in range(19, 23)]

INDEX_URL = ("https://www.fly.faa.gov/adv/adv_list?whichAdvisories=ATCSCC&advisoryCategory=All"
             "&date={day}&airflow=true&stop=true&gStop=true&gDelay=true&route=true&other=true")
BODY_URL = "https://www.fly.faa.gov/adv/adv_otherdis?adv_date={mdy}&advn={num}"

# ----------------------------------------------------------------- crawl

_last_start = [0.0]


def _get(url):
    """Sequential polite GET: >= FAA_PAUSE_S between starts; 5 tries on 429/5xx/network."""
    for attempt in range(5):
        wait = FAA_PAUSE_S - (time.monotonic() - _last_start[0])
        if wait > 0:
            time.sleep(wait)
        _last_start[0] = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            err = e
        except (urllib.error.URLError, OSError) as e:
            err = e
        if attempt == 4:
            raise err
        time.sleep(30 * 2 ** attempt)


def faa_index_rows(page):
    """(number, control element, title, send time) per index row."""
    rx = re.compile(r'advn=(\d+)">\s*\d+\s*</a>\s*</td>\s*<td>(.*?)</td>\s*<td>.*?</td>\s*'
                    r'<td>(.*?)</td>\s*<td>(.*?)</td>', re.S)
    rows = []
    for num, ctl, title, sent in rx.findall(page):
        title = re.sub(r"<BR\s*/?>", " ", title, flags=re.I)
        rows.append(tuple(html.unescape(x).strip() for x in (num, ctl, title, sent)))
    return rows


def faa_wanted(title):
    t = title.upper()
    if "PROPOSED" in t or "AIRSPACE FLOW" in t or re.search(r"\bAFP\b", t):
        return False
    return bool(re.search(r"GROUND STOP|GROUND DELAY|\bGS\b|\bGDP\b", t))


def crawl_faa(days=CRAWL_DAYS, log=print):
    for day in days:
        d = RAW_FAA / day[:7] / day
        d.mkdir(parents=True, exist_ok=True)
        idx = d / "index.html"
        if not idx.exists():
            raw = _get(INDEX_URL.format(day=day))
            if f"ATCSCC ADVISORIES FOR {day}" not in raw.decode("latin-1"):
                raise RuntimeError(f"index for {day} lacks the expected header")
            idx.write_bytes(raw)
        page = idx.read_bytes().decode("latin-1")
        mdy = f"{day[5:7]}{day[8:10]}{day[:4]}"
        for num, ctl, title, sent in faa_index_rows(page):
            if not faa_wanted(title):
                continue
            f = d / f"{int(num):03d}.html"
            if f.exists():
                continue
            try:
                raw = _get(BODY_URL.format(mdy=mdy, num=num))
            except Exception as e:  # logged and skipped; re-run reuses the cache
                log(f"FAILED {day} {num}: {e}")
                continue
            if b"ADVZY" not in raw:
                log(f"no ADVZY in {day} {num}")
                continue
            f.write_bytes(raw)
        log(f"crawled {day}")


# ----------------------------------------------------------------- parse

_KEY = re.compile(r"^([A-Z][A-Z0-9 ,/()&.+-]*?):\s*(.*)$")
_PERIOD = re.compile(r"(\d{2}/\d{4})Z?\s*-\s*(\d{2}/\d{4})Z?")
_TOKEN = re.compile(r"(\d{2})/(\d{2})(\d{2})")


def _time(token, ref):
    """`21/1833` -> the datetime on day 21 of the month nearest `ref` (+-3 days)."""
    dd, hh, mm = (int(x) for x in _TOKEN.fullmatch(token).groups())
    for off in (0, 1, -1, 2, -2, 3, -3):
        c = ref + dt.timedelta(days=off)
        if c.day == dd:
            return dt.datetime(c.year, c.month, c.day, hh % 24, mm) + dt.timedelta(days=hh // 24)
    return None


def _fields(pre):
    out, cur = {}, None
    for line in pre.splitlines():
        if line[:1] in (" ", "\t"):
            if cur and line.strip():
                out[cur] += " " + line.strip()
            continue
        m = _KEY.match(line.rstrip())
        if m:
            cur = m.group(1).strip()
            out[cur] = m.group(2).strip()
        elif not line.strip():
            continue
    return out


def _iso(d):
    return d.strftime("%Y-%m-%dT%H:%M") if d else None


def parse_advisory(page, day):
    """Parse one advisory page; None when not parsed."""
    m = re.search(r"<TH class=header[^>]*>(.*?)</TH>", page, re.S | re.I)
    if not m:
        return None
    head = html.unescape(m.group(1)).replace("\xa0", " ").strip()
    hm = re.search(r"ATCSCC ADVZY (\d+) (\S+) \d\d/\d\d/\d\d\d\d (.*)", head)
    if not hm:
        return None
    num, title = int(hm.group(1)), hm.group(3).strip().upper()
    pm = re.search(r"<PRE>(.*?)</PRE>", page, re.S | re.I)
    if not pm:
        return None
    f = _fields(html.unescape(pm.group(1)))
    sm = re.search(r"SIGNATURE:.*?<TD class=val>\s*(\d\d)/(\d\d)/(\d\d) (\d\d):(\d\d)", page, re.S)
    if not sm:
        return None
    yy, mo, dd, hh, mi = (int(x) for x in sm.groups())
    issued = dt.datetime(2000 + yy, mo, dd, hh, mi)
    ref = dt.datetime.strptime(day, "%Y-%m-%d")

    def period(key):
        pm_ = _PERIOD.search(f.get(key, ""))
        return (_time(pm_.group(1), ref), _time(pm_.group(2), ref)) if pm_ else (None, None)

    def first_token(key):
        t = _TOKEN.search(f.get(key, ""))
        return _time(t.group(0), ref) if t else None

    ctl = (f.get("CTL ELEMENT", "").split() or [None])[0]
    a = {"num": num, "date": day, "id": f"{day.replace('-', '')}-{num:03d}", "issued": issued,
         "ctl": ctl, "program_rate": f.get("PROGRAM RATE") or None,
         "exempt_raw": f.get("EXEMPT DEP FACILITIES", ""), "total": None, "max": None, "avg": None,
         "scope_raw": "", "cnx": False}
    ints = lambda s: [int(x) for x in re.findall(r"\d+", s or "")]  # noqa: E731
    if "GROUND STOP PERIOD" in f:
        a["type"] = "GS"
        a["start"], a["end"] = period("GROUND STOP PERIOD")
        a["scope_raw"] = f.get("DEP FACILITIES INCLUDED", "")
        v = ints(f.get("NEW TOTAL, MAXIMUM, AVERAGE DELAYS"))
        if len(v) == 3:
            a["total"], a["max"], a["avg"] = v
    elif "GS CNX PERIOD" in f or "GDP CNX PERIOD" in f:
        key = "GS CNX PERIOD" if "GS CNX PERIOD" in f else "GDP CNX PERIOD"
        a["type"] = "GS" if key.startswith("GS") else "GDP"
        a["cnx"] = True
        a["start"] = a["end"] = first_token(key)
        if not title.startswith("CDM"):
            a["start"] = a["end"] = issued
    elif "ARRIVALS ESTIMATED FOR" in f and "PROPOSED" not in title:
        a["type"] = "GDP"
        a["start"], a["end"] = period("ARRIVALS ESTIMATED FOR")
        a["scope_raw"] = f.get("DEP SCOPE", "")
        mx, av = ints(f.get("MAXIMUM DELAY")), ints(f.get("AVERAGE DELAY"))
        a["max"] = mx[0] if mx else None
        a["avg"] = av[0] if av else None
    elif re.fullmatch(r"[A-Z0-9]{3}", f.get("DESTINATION AIRPORT", "")) and "GROUND STOP" in title:
        a["type"] = "GS"
        a["ctl"] = f["DESTINATION AIRPORT"]
        if "CANCEL" in title:
            a["cnx"] = True
            a["start"] = a["end"] = issued
            a["scope_raw"] = f.get("RELEASED FACILITIES", "")
        else:
            a["start"], a["end"] = period("EVENT TIME")
            a["scope_raw"] = f.get("FACILITIES INCLUDED", "")
            r = f.get("REASON", "").strip()
            a["reason_cat"], a["reason_text"] = (r or None), None
    else:
        return None
    im = f.get("IMPACTING CONDITION")
    if im is not None:
        cat, _, txt = im.partition("/")
        a["reason_cat"], a["reason_text"] = (cat.strip() or None), (txt.strip() or None)
    a.setdefault("reason_cat", None)
    a.setdefault("reason_text", None)
    if not (a["ctl"] and a["start"] and a["end"] and a["issued"]):
        return None
    return a


def link_programs(advs):
    """Sets action, planned_end, trimmed end; returns (revises, cancels, orphan_cnx)."""
    revises, cancels, orphans = [], [], 0
    active = {}
    for a in advs:
        a["planned_end"] = a["end"]
    for a in sorted(advs, key=lambda x: (x["issued"], x["id"])):
        key = (a["type"], a["ctl"])
        cur = active.get(key)
        if a["cnx"]:
            a["action"] = "CNX"
            if cur and cur["end"] > a["start"]:
                cancels.append((a["id"], cur["id"]))
                cur["end"] = max(cur["start"], a["start"])
                active[key] = None
            else:
                orphans += 1
        else:
            if cur and cur["end"] > a["issued"]:
                a["action"] = "REVISION"
                revises.append((a["id"], cur["id"]))
                cur["end"] = max(cur["start"], a["issued"])
            else:
                a["action"] = "NEW"
            active[key] = a
    return revises, cancels, orphans


# ----------------------------------------------------------------- reference

def load_airports(csv_path=AIRPORTS_CSV):
    """{iata: (lat, lon)} per the section 5 OurAirports rule."""
    rank = {"large_airport": 3, "medium_airport": 2, "small_airport": 1}
    best = {}
    with open(csv_path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            c = r["iata_code"]
            if not c or not r["latitude_deg"]:
                continue
            k = (r["iso_country"] == "US", rank.get(r["type"], 0))
            if c not in best or k > best[c][0]:
                best[c] = (k, (float(r["latitude_deg"]), float(r["longitude_deg"])))
    return {c: v[1] for c, v in best.items()}


def load_nasr_artcc(codes, airports_csv=AIRPORTS_CSV, nasr_zip=NASR_ZIP):
    """({iata: artcc}, {artcc: name}) for the BTS codes in `codes`."""
    regions = {"US", "PR", "VI", "GU", "MP", "AS"}
    by_iata, by_ident = {}, {}
    with open(airports_csv, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["iso_country"] not in regions or not r["gps_code"]:
                continue
            if r["iata_code"]:
                by_iata.setdefault(r["iata_code"], r["gps_code"])
            by_ident.setdefault(r["ident"], r["gps_code"])
    gps = {}
    for c in codes:
        g = by_iata.get(c) or by_ident.get("K" + c)
        if g:
            gps[c] = g
    by_icao, by_lid, names = {}, {}, {}
    with zipfile.ZipFile(nasr_zip) as z:
        text = z.read("APT_BASE.csv").decode("latin-1")
    for r in csv.DictReader(io.StringIO(text)):
        a = r.get("RESP_ARTCC_ID", "").strip()
        if not a:
            continue
        by_icao[r["ICAO_ID"].strip()] = a
        by_lid[r["ARPT_ID"].strip()] = a
        names.setdefault(a, r["ARTCC_NAME"].strip().title())
    out = {}
    for c in codes:
        a = by_icao.get(gps.get(c)) or by_lid.get(c)
        if a:
            out[c] = a
    return out, names


def _dist_nm(p, q):
    la1, lo1, la2, lo2 = map(math.radians, (*p, *q))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * EARTH_NM * math.asin(min(1.0, math.sqrt(h)))


def _tokens(text, airports):
    """(artccs, airports) named by whitespace/comma tokens."""
    art, apt = set(), set()
    for t in re.split(r"[\s,]+", text or ""):
        if re.fullmatch(r"Z[A-Z]{2}", t):
            art.add(t)
        elif t in airports:
            apt.add(t)
        elif re.fullmatch(r"K[A-Z0-9]{3}", t) and t[1:] in airports:
            apt.add(t[1:])
    return art, apt


def resolve_scope(a, airports, artcc_of):
    """Fills tier, nm, parsed, scope_artcc, scope_airports, exempt_artcc, exempt_airports."""
    text = a["scope_raw"].strip()
    tier = None
    m = re.match(r"\(([^)]*)\)\s*(.*)", text, re.S)
    if m:
        tier, text = m.group(1), m.group(2)
    a["tier"], a["nm"] = tier, None
    ex_art, ex_apt = _tokens(a["exempt_raw"], airports)
    a["exempt_artcc"], a["exempt_airports"] = ex_art, ex_apt
    art, apt = set(), set()
    if re.fullmatch(r"\d+", text.strip()):
        a["nm"] = int(text)
        if a["ctl"] in airports:
            c = airports[a["ctl"]]
            apt = {x for x, p in airports.items() if _dist_nm(c, p) <= a["nm"]} - ex_apt
    elif tier is None and re.fullmatch(r"ALL(\s*\+\s*CZ[A-Z_]*)?", text.strip()):
        art = set(artcc_of.values())
    else:
        art, apt = _tokens(text, airports)
    a["scope_artcc"], a["scope_airports"] = art, apt
    a["parsed"] = bool(art or apt)
    return a


# ----------------------------------------------------------------- joins

def _dt(s):
    return dt.datetime.fromisoformat(s) if s else None


def _hours(lo, hi):
    h = lo.replace(minute=0, second=0, microsecond=0)
    while h <= hi:
        yield h
        h += dt.timedelta(hours=1)


def _index(advs, kinds):
    idx = defaultdict(list)
    for a in advs:
        if a["cnx"] or not a["parsed"] or a["type"] not in kinds:
            continue
        for h in _hours(a["start"], a["end"]):
            idx[(a["ctl"], h)].append(a)
    return idx


def under_advisory(legs, advs, airports, artcc_of):
    """[(leg id, adv id, basis)]."""
    idx = _index(advs, ("GS", "GDP"))
    out = []
    for lg in legs:
        o = lg["origin"]
        oa = artcc_of.get(o)
        sd, sa = _dt(lg["sched_dep_utc"]), _dt(lg["sched_arr_utc"])
        seen = set()
        for t in {sd.replace(minute=0, second=0), sa.replace(minute=0, second=0)}:
            for a in idx.get((lg["dest"], t), ()):
                if a["id"] in seen:
                    continue
                when = sd if a["type"] == "GS" else sa
                if not (a["start"] <= when <= a["end"]):
                    continue
                if o in a["exempt_airports"] or (oa and oa in a["exempt_artcc"]):
                    continue
                if o in a["scope_airports"]:
                    basis = "distance" if a["nm"] is not None else "airport"
                elif oa and oa in a["scope_artcc"]:
                    basis = "artcc"
                else:
                    continue
                seen.add(a["id"])
                out.append((lg["id"], a["id"], basis))
    return out


def waited_during(legs, advs):
    """[(leg id, adv id, overlap_min)] for ground stops."""
    idx = _index(advs, ("GS",))
    out = []
    for lg in legs:
        if not lg.get("dep_utc") or lg.get("cancelled"):
            continue
        sd, dp = _dt(lg["sched_dep_utc"]), _dt(lg["dep_utc"])
        oa = lg["_artcc"]
        seen = set()
        for h in _hours(min(sd, dp), max(sd, dp)):
            for a in idx.get((lg["dest"], h), ()):
                if a["id"] in seen:
                    continue
                if not (lg["origin"] in a["scope_airports"] or (oa and oa in a["scope_artcc"])):
                    continue
                if sd < a["end"] and dp > a["start"]:
                    sec = (min(dp, a["end"]) - max(sd, a["start"])).total_seconds()
                    ov = int(sec // 60)
                    if ov > 0:
                        seen.add(a["id"])
                        out.append((lg["id"], a["id"], ov))
    return out


# ----------------------------------------------------------------- build

def load_advisories():
    advs, unparsed = [], 0
    for day in CRAWL_DAYS:
        d = RAW_FAA / day[:7] / day
        for f in sorted(d.glob("[0-9][0-9][0-9].html")):
            a = parse_advisory(f.read_bytes().decode("latin-1"), day)
            if a is None:
                unparsed += 1
            else:
                advs.append(a)
    return advs, unparsed


def _props(a):
    return {"id": a["id"], "num": a["num"], "date": a["date"], "type": a["type"],
            "action": a["action"], "ctl_element": a["ctl"], "start_utc": _iso(a["start"]),
            "end_utc": _iso(a["end"]), "planned_end_utc": _iso(a["planned_end"]),
            "issued_utc": _iso(a["issued"]), "reason_category": a["reason_cat"],
            "reason_text": a["reason_text"], "total_delay": a["total"], "max_delay": a["max"],
            "avg_delay": a["avg"], "program_rate": a["program_rate"],
            "scope_raw": a["scope_raw"] + (f" EXEMPT {a['exempt_raw']}" if a["exempt_raw"] else ""),
            "scope_tier": a["tier"], "scope_nm": a["nm"], "scope_parsed": a["parsed"]}


def main():
    crawl_faa()
    legs = [json.loads(l) for l in open(LEGS)]
    leg_dates = sys.argv[1].split(",") if len(sys.argv) > 1 else LEG_DATES
    demo = [l for l in legs if l["date"] in leg_dates]
    airports = load_airports()
    codes = sorted({x for l in demo for x in (l["origin"], l["dest"])})
    artcc_of, names = load_nasr_artcc(codes)
    airports_store = set(codes)
    advs, unparsed = load_advisories()
    revises, cancels, orphans = link_programs(advs)
    store_apts = {c: airports[c] for c in codes if c in airports}
    for a in advs:
        resolve_scope(a, store_apts, artcc_of)
    for l in demo:
        l["_artcc"] = artcc_of.get(l["origin"])
    under = under_advisory(demo, advs, store_apts, artcc_of)
    waited = waited_during(demo, advs)

    byid = {a["id"]: a for a in advs}
    keep = {a["id"] for a in advs if a["date"] in STORE_DATES}
    keep |= {x[1] for x in under} | {x[1] for x in waited}
    keep |= {x for p in revises + cancels if p[0] in keep for x in p}
    kept = sorted(keep)
    kset = set(kept)
    revises_k = [list(p) for p in revises if p[0] in kset and p[1] in kset]
    cancels_k = [list(p) for p in cancels if p[0] in kset and p[1] in kset]
    targets = [[i, byid[i]["ctl"]] for i in kept if byid[i]["ctl"] in airports_store]
    # the store's airports are the demo legs' airports
    scopes_art = sorted([i, c] for i in kept for c in byid[i]["scope_artcc"])
    scopes_apt = sorted([i, c] for i in kept for c in byid[i]["scope_airports"] if c in airports_store)
    artccs = set(artcc_of.values()) | {c for _, c in scopes_art}
    under_k = [list(x) for x in under]
    waited_k = [list(x) for x in waited]
    basis_n = defaultdict(int)
    for x in under:
        basis_n[x[2]] += 1
    stats = {
        "advisories": len(kept), "parsed_pages": len(advs), "unparsed_pages": unparsed,
        "orphan_cnx": orphans, "demo_legs": len(demo),
        "airports": len(codes), "airports_with_artcc": len(artcc_of),
        "revises": len(revises_k), "cancels": len(cancels_k), "targets": len(targets),
        "scopes_artcc": len(scopes_art), "scopes_airport": len(scopes_apt),
        "artcc_nodes": len(artccs),
        "under_advisory": len(under_k), "under_by_basis": dict(basis_n),
        "under_legs": len({x[0] for x in under_k}),
        "waited_during": len(waited_k), "waited_legs": len({x[0] for x in waited_k}),
        "unparsed_scopes": sum(1 for i in kept if not byid[i]["parsed"]),
    }
    out = {"artcc_of": artcc_of,
           "artccs": [[c, names.get(c, "")] for c in sorted(artccs)],
           "advisories": [_props(byid[i]) for i in kept],
           "revises": revises_k, "cancels": cancels_k, "targets": targets,
           "scopes_artcc": scopes_art, "scopes_airport": scopes_apt,
           "under_advisory": under_k, "waited_during": waited_k, "stats": stats}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    sys.exit(main())
