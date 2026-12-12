"""The walk back along the aircraft and the two root rules (design notes 05-decision-logic.md, verbatim where given)."""
from __future__ import annotations

import datetime as dt
import json
import re
from functools import lru_cache
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parent.parent
QUERIES = ROOT / "queries"
LATE_MIN, HEAVY_MIN, CANCEL_WINDOW_MIN, MIN_TURN_MIN, MAX_HOPS = 15, 60, 1440, 50, 6
EPOCH = dt.datetime(2000, 1, 1)


class NoCoverage(Exception):
    """A date outside the store's leg dates."""
    def __init__(self, store, first, last, day):
        super().__init__(f"store {store} covers {first}..{last}; no data for {day} "
                         f"(leg dates are scheduled local departure dates)")
        self.first, self.last, self.day = first, last, day


# ---------------------------------------------------------------- stores and statements

class Store:
    """A read-only Relate connection that remembers its path (committed stores are never opened writable, 04 §3)."""
    def __init__(self, path, read_only=True):
        self.full_path = str(Path(path).resolve())
        try:
            self.path = str(Path(path).resolve().relative_to(ROOT))
        except ValueError:
            self.path = str(path)
        self.conn = relate.connect(self.full_path, read_only=read_only)
        self._dates = None

    def cursor(self):
        return self.conn.cursor()

    def close(self):
        self.conn.close()


def open_store(path, read_only=True):
    return Store(path, read_only)


@lru_cache(maxsize=None)
def statement(name: str) -> str:
    return (QUERIES / f"{name}.cypher").read_text()


def _plain(v):
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(v, dt.date):
        return v.isoformat()
    if isinstance(v, list):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    return v


def run(db, name, params=None):
    """Run queries/<name>.cypher; rows as plain dicts (temporals as ISO strings)."""
    return run_text(db, statement(name), params)


def run_text(db, text, params=None):
    cur = db.cursor()
    cur.execute(text, params or {})
    return [{k: _plain(v) for k, v in r.items()} for r in cur.fetchall()]


def store_dates(db):
    if db._dates is None:
        r = run(db, "store_dates")[0]
        db._dates = (r["first"], r["last"])
    return db._dates


def require_date(db, day):
    first, last = store_dates(db)
    if first is None or not (first <= day <= last):
        raise NoCoverage(db.path, first, last, day)


# ---------------------------------------------------------------- min turns (05 §2)

@lru_cache(maxsize=1)
def min_turn_table():
    return json.loads((ROOT / "web" / "data" / "min_turn.json").read_text())


def min_turn_for(table, carrier, airport):
    return table["carrier_airport"].get(f"{carrier}:{airport}", table["carrier"].get(carrier, table["global"]))


def min_turn_params(table=None):
    table = table or min_turn_table()
    return {"mt_ca": table["carrier_airport"], "mt_carrier": table["carrier"], "mt_global": table["global"]}


def _mins(iso):
    if iso is None:
        return None
    t = iso if isinstance(iso, dt.datetime) else dt.datetime.fromisoformat(str(iso).replace("Z", ""))
    return int((t - EPOCH).total_seconds() // 60)


# ---------------------------------------------------------------- the soft rule (05 §4, verbatim)

BTS_CAUSES = (("late_aircraft_min", "late aircraft delay"), ("carrier_min", "carrier delay"),
              ("weather_min", "weather delay"), ("nas_min", "NAS delay"), ("security_min", "security delay"))
OWN_CAUSES = ("carrier_min", "weather_min", "nas_min", "security_min")


def _bts_check(leg, claim, threshold):
    """'agrees' / 'disagrees' / None (BTS coded nothing at or above the threshold to check).
    claim 'own': the delay started here; 'inherited': it came from the inbound aircraft; 'cancelled'."""
    if claim == "cancelled":
        return "agrees" if leg["cancelled"] else "disagrees"
    if leg["cancelled"] or all(leg.get(k) is None for k, _ in BTS_CAUSES):
        return None
    la = leg.get("late_aircraft_min") or 0
    own = max(leg.get(k) or 0 for k in OWN_CAUSES)
    if claim == "inherited":
        return "agrees" if la >= threshold else ("disagrees" if own >= threshold else None)
    return "agrees" if own >= threshold else ("disagrees" if la >= threshold else None)


def _cause(leg, keys):  # largest field among keys, ties to the first in BTS_CAUSES order; (None, 0) if all 0
    key, label = max(((k, lab) for k, lab in BTS_CAUSES if k in keys), key=lambda kv: leg.get(kv[0]) or 0)
    return (label, leg.get(key) or 0) if (leg.get(key) or 0) > 0 else (None, 0)


def attribute(path, min_turn=None, threshold=15, heavy=60, v1=False):
    out = _attribute(path, min_turn=min_turn, threshold=threshold, heavy=heavy, v1=v1)
    for row in path:
        if row.get("bts") is None:
            row["bts"] = "none"
    return out


def _attribute(path, min_turn=None, threshold=15, heavy=60, v1=False):
    if min_turn is None and v1:
        min_turn = 50
    table = min_turn_table() if min_turn is None else None
    anchor, ups = path[0], path[1:]
    carry = []
    for i, u in enumerate(ups):
        below = path[i]
        mt = min_turn if table is None else min_turn_for(table, below.get("carrier"), below.get("origin"))
        gap = _mins(below["sched_dep_utc"]) - _mins(u["sched_arr_utc"])
        slack = gap - mt
        late = 0 if (u["cancelled"] or u["arr_delay"] is None) else max(0, u["arr_delay"])
        passed = max(0, late - max(0, slack))
        u.update(turn_gap_min=gap, min_turn_min=mt, slack_min=slack, absorbed_min=late - passed, passed_min=passed,
                 is_root=False, bts=None)
        carry.append(passed)
    walk_on = (lambda c: c > 0) if v1 else (lambda c: c >= threshold)
    anchor["bts"] = None
    out = {"status": "cancelled" if anchor["cancelled"] else "late", "root": None, "reason": None, "end": None,
           "path": path}
    if not anchor["cancelled"] and (anchor["arr_delay"] is None or anchor["arr_delay"] < threshold):
        out["status"] = "not late"
        return out
    root_claim = None
    if ups and carry[0] >= threshold:  # walk back while the delay keeps propagating
        for i, u in enumerate(ups):
            if i + 1 < len(ups) and walk_on(carry[i + 1]):
                continue
            nxt = ups[i + 1] if i + 1 < len(ups) else None
            if (nxt is not None and nxt["cancelled"] and (u["dep_delay"] or 0) >= threshold
                    and (u["late_aircraft_min"] or 0) >= threshold and (u["arr_delay"] or 0) >= threshold):
                # u's delay is inherited from the aircraft that the cancelled leg directly upstream never flew
                out["root"], out["reason"] = nxt, f"cancelled upstream ({nxt['cancel_code']})"
                root_claim = "cancelled"
            elif not u["cancelled"] and (u["arr_delay"] or 0) >= threshold:
                out["root"] = u
                root_claim = "own"
                label, v = _cause(u, OWN_CAUSES)
                if _bts_check(u, "own", threshold) == "disagrees":
                    label, v = _cause(u, [k for k, _ in BTS_CAUSES])
                    out["reason"] = f"inferred; BTS coded {label} {v} min at {u['origin']}"
                elif label is None:
                    out["reason"] = f"delay with no BTS cause at {u['origin']}"
                else:
                    out["reason"] = f"{label} at {u['origin']}"
            break
    if out["root"] is None and (anchor["cancelled"] or (anchor["arr_delay"] or 0) >= heavy):
        # nearest upstream cancellation, only if contiguous (every leg in between is cancelled or passes delay on)
        # and scheduled within 24 h of the anchor (without these, 2026-09-21:OO:5042:ORD was blamed on a
        # cancellation two days back, behind on-time legs)
        for i, u in enumerate(ups):
            if u["cancelled"]:
                if _mins(anchor["sched_dep_utc"]) - _mins(u["sched_dep_utc"]) <= 1440:
                    out["root"], out["reason"] = u, f"cancelled upstream ({u['cancel_code']})"
                    root_claim = "cancelled"
                break
            if carry[i] <= 0:
                break
    if out["root"] is not None:
        out["root"]["is_root"] = True
        root_idx = next(i for i, u in enumerate(ups) if u is out["root"])
        for i, u in enumerate(ups):
            if i > root_idx:
                continue
            if u["cancelled"]:
                u["bts"] = _bts_check(u, "cancelled", threshold)
            elif i == root_idx:
                u["bts"] = _bts_check(u, root_claim, threshold)
            elif (u["arr_delay"] or 0) >= threshold:
                u["bts"] = _bts_check(u, "inherited", threshold)
        anchor["bts"] = "agrees" if anchor["cancelled"] else _bts_check(anchor, "inherited", threshold)
    else:
        out["end"] = trace_end(path, threshold)
        out["reason"] = "no upstream cause: " + _end_text(out["end"], ups[0] if ups else None, threshold)
        if not anchor["cancelled"] and (anchor["late_aircraft_min"] or 0) >= threshold:
            anchor["bts"] = "disagrees"
    return out


def _end_text(end, inbound, threshold=15):
    if end == "no_link":
        return "no earlier leg on this aircraft"
    if end == "inbound_cancelled":
        code = inbound["cancel_code"]
        return f"the inbound {inbound['leg_id']} was cancelled" + (f" ({code})" if code else "")
    if end == "inbound_diverted":
        return f"the inbound {inbound['leg_id']} diverted (no arrival)"
    if end == "inbound_uncoded":
        return f"the inbound {inbound['leg_id']} arrived {inbound['arr_delay']:+d} min (under {threshold})"
    return "the delay is absorbed by turns"


def trace_end(path, threshold=15):   # PREREG A2.9's names for an untraceable end
    if len(path) < 2:
        return "no_link"
    p = path[1]
    if p["cancelled"]:
        return "inbound_cancelled"
    if p["arr_delay"] is None:
        return "inbound_diverted"
    return "inbound_uncoded" if p["arr_delay"] < threshold else "absorbed_by_turn"


# ---------------------------------------------------------------- the hard rule (05 §6) and the QPP (05 §5)

def bts_rule_root(path, threshold=15):
    walk = []
    for u in path[1:]:
        if not (u["cancelled"] or (u["arr_delay"] is not None and u["arr_delay"] >= threshold)):
            break
        walk.append(u)
    return next((u for u in walk if u["cancelled"] or (u["late_aircraft_min"] or 0) < threshold),
                walk[-1] if walk else None)


def qpp_agrees(res, qpp_root):
    root = res["root"]
    if root is not None and root["cancelled"]:
        return None                       # a cancellation root: outside the QPP rule
    return qpp_root == (root["leg_id"] if root else None)   # both None counts as agreeing


def qpp_root(db, leg_id, threshold=15, max_hops=MAX_HOPS):
    rows = run(db, "why_root_qpp", {"id": leg_id, "max_hops": max_hops, "threshold": threshold,
                                    **min_turn_params()})
    return rows[0]["root_leg_id"] if rows else None


# ---------------------------------------------------------------- point in time (05 §9)

def to_utc_naive(as_of):
    if as_of is None:
        return None
    t = dt.datetime.fromisoformat(str(as_of).replace("Z", "+00:00"))
    if t.tzinfo is not None:
        t = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return t.strftime("%Y-%m-%dT%H:%M:%S")


def mask_leg(leg, as_of):
    """The leg as known at the cut-off as_of (naive UTC ISO): later outcomes hidden, with a status."""
    t = _mins(as_of)
    out = dict(leg)
    sdep, sarr = _mins(leg.get("sched_dep_utc")), _mins(leg.get("sched_arr_utc"))
    dep = _mins(leg.get("dep_utc")) if leg.get("dep_utc") else (
        sdep + leg["dep_delay"] if sdep is not None and leg.get("dep_delay") is not None else None)
    arr = _mins(leg.get("arr_utc")) if leg.get("arr_utc") else (
        sarr + leg["arr_delay"] if sarr is not None and leg.get("arr_delay") is not None else None)
    known_cancel = sdep is not None and sdep <= t
    if not (dep is not None and dep <= t):
        out.update(dep_utc=None, dep_delay=None)
    if not (arr is not None and arr <= t):
        out.update(arr_utc=None, arr_delay=None, **{k: None for k, _ in BTS_CAUSES})
    if not known_cancel:
        out.update(cancelled=False, cancel_code=None)
    if sdep is None:
        status = "unknown"
    elif leg.get("cancelled") and known_cancel:
        status = "cancelled"
    elif arr is not None and arr <= t:
        status = "arrived"
    elif dep is not None and dep <= t:
        status = "departed"
    elif sdep > t:
        status = "scheduled"
    else:
        status = "unknown"
    out["status"] = status
    return out


# ---------------------------------------------------------------- the question

def path_of(db, leg_id, max_hops=MAX_HOPS):
    return run(db, "why_late", {"id": leg_id, "max_hops": max_hops})


def why(db, leg_id, as_of=None, min_turn=None, v1=False):
    """The path back from leg_id and its attribution: {leg_id, found, status, root, reason, end, path}."""
    rows = path_of(db, leg_id)
    if not rows or rows[0]["leg_id"] is None:
        return {"leg_id": leg_id, "found": False, "status": None, "root": None, "reason": None, "end": None,
                "path": []}
    as_of = to_utc_naive(as_of)
    if as_of:
        rows = [mask_leg(r, as_of) for r in rows]
        if rows[0]["status"] not in ("arrived", "cancelled"):
            return {"leg_id": leg_id, "found": True, "status": rows[0]["status"], "root": None, "reason": None,
                    "end": None, "path": rows, "as_of": as_of}
    res = attribute(rows, min_turn=min_turn, v1=v1)
    return {"leg_id": leg_id, "found": True, **res, "as_of": as_of}


# ---------------------------------------------------------------- flight arguments (07 §1)

LEG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}:")
FLIGHT_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]|[0-9][A-Za-z])(\d{1,4})$")
NUMBER_RE = re.compile(r"^\d{1,4}$")


class Ambiguous(Exception):
    def __init__(self, message, candidates):
        super().__init__(message)
        self.candidates = candidates


def lookup(db, carrier, flight, date):
    return run(db, "flight_lookup", {"carrier": carrier.upper(), "flight": str(int(flight)), "date": date})


def lookup_marketed(db, carrier, flight, date):
    """Legs sold as carrier+flight (codeshare: the number on the ticket) rather than operated under it."""
    return run(db, "flight_lookup_marketed", {"carrier": carrier.upper(), "flight": int(flight), "date": date})


def marketed_note(carrier, flight, row):
    """What to tell the traveller when a marketed number resolved to another carrier's leg."""
    name = re.sub(r"\s+(Inc\.?|Co\.?|Corp\.?)$", "", row.get("marketing_name") or "")
    sold = f"{name} ({carrier.upper()})" if name else carrier.upper()
    op = row["operating"]
    op_name = re.sub(r"\s+(Inc\.?|Co\.?|Corp\.?)$", "", row.get("operating_name") or "")
    by = f"{op_name} ({op[:2]})" if op_name else op[:2]
    return {"flight": f"{carrier.upper()}{int(flight)}", "operated_as": op, "leg_id": row["leg_id"],
            "text": f"{carrier.upper()}{int(flight)} is sold by {sold} and operated by {by} as {op}; "
                    f"answering for {row['leg_id']}"}


def resolve_leg(db, arg, date=None, verb="why", marketed=None):
    """A leg id, a flight + date, or a bare number + date -> one leg id (raises SystemExit / Ambiguous).
    If marketed is a dict and the flight resolved as a codeshare number, it is filled with marketed_note()."""
    arg = arg.strip()
    if LEG_RE.match(arg):
        return arg
    m = FLIGHT_RE.match(arg)
    if m:
        if not date:
            raise SystemExit(f"{verb}: {arg} is a flight number; add --date YYYY-MM-DD (its scheduled local departure "
                             f"date), e.g. {verb} {arg} --date 2026-09-20, or pass a leg id")
        rows = lookup(db, m.group(1), m.group(2), date)
        if not rows:
            rows = lookup_marketed(db, m.group(1), m.group(2), date)
            if len(rows) == 1 and marketed is not None:
                marketed.update(marketed_note(m.group(1), m.group(2), rows[0]))
        if not rows:
            require_date(db, date)
            raise SystemExit(f"{verb}: no leg {m.group(1).upper()}{int(m.group(2))} on {date} in this store")
        if len(rows) > 1:
            raise Ambiguous("several legs match; pass one of:\n" + "\n".join(f"  {r['leg_id']}" for r in rows),
                            [r["leg_id"] for r in rows])
        return rows[0]["leg_id"]
    if NUMBER_RE.match(arg):
        if not date:
            raise SystemExit(f"{verb}: {arg} has no carrier code; add --date YYYY-MM-DD and a carrier, or pass a leg id")
        found = []
        for c in sorted(min_turn_table()["carrier"]):
            for r in lookup(db, c, arg, date):
                found.append((r["sched_dep_utc"], f"{c}{int(arg)}", r))
        if not found:
            require_date(db, date)
        found.sort(key=lambda x: x[0])
        listed = ", ".join(f"{name} {r['origin']}→{r['dest']} ({r['leg_id']})" for _, name, r in found)
        raise Ambiguous(f"{arg} has no carrier code; pass one of these flights or leg ids:\n"
                        f"  {arg} on {date}: {listed}", [r["leg_id"] for _, _, r in found])
    raise SystemExit(f"{verb}: {arg!r} is not a leg id (YYYY-MM-DD:CC:NNNN:XXX) or a flight (DL1018)")
