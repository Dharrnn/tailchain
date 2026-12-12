"""Live replay and watch (design notes 07 §5): `tailchain replay` commits a replayed day into a directory store step by
step; `tailchain watch` follows it through `relate serve --read-only=live` and prints knock-on alerts.

The knock-on rule (knock_on), the blanking (known_at), the events (replay_events) and the step schedule (steps) are
pure functions, shared by the writer, the live watcher and the in-memory replay (simulate) that backs the
knock_on_alerts MCP tool and the tests.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import secrets
import socket
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import relate

from tailchain import graph

ROOT = graph.ROOT
RELATE = ROOT / "tools" / "relate"
LATE_MIN, STEP_MIN, SPEED, BLANK_BATCH, MAX_HOPS = 15, 5, 600, 2000, 6
KINDS = ("dep", "arr", "divert", "cancel")
CAUSES = ("late_aircraft_min", "carrier_min", "weather_min", "nas_min", "security_min")
FIELDS = ("dep_utc", "dep_delay", "arr_utc", "arr_delay", "cancelled", "cancel_code", "diverted") + CAUSES

BLANK = """UNWIND $rows AS r MATCH (l:Leg {id: r.id})
SET l.dep_utc = localdatetime(r.dep_utc), l.dep_delay = r.dep_delay,
    l.arr_utc = localdatetime(r.arr_utc), l.arr_delay = r.arr_delay,
    l.cancelled = r.cancelled, l.cancel_code = r.cancel_code, l.diverted = r.diverted,
    l.late_aircraft_min = r.late_aircraft_min, l.carrier_min = r.carrier_min, l.weather_min = r.weather_min,
    l.nas_min = r.nas_min, l.security_min = r.security_min"""
CREATE_REPLAY = """CREATE (:Replay {day: date($day), start: localdatetime($start), end: localdatetime($end), seq: 0,
                 step_min: $step, sim_until: localdatetime($start), wall_ms: $w, done: false})"""
APPLY = {
    "dep": "SET l.dep_utc = localdatetime(e.dep_utc), l.dep_delay = e.dep_delay",
    "arr": "SET l.arr_utc = localdatetime(e.arr_utc), l.arr_delay = e.arr_delay, "
           "l.late_aircraft_min = e.late_aircraft_min, l.carrier_min = e.carrier_min, l.weather_min = e.weather_min, "
           "l.nas_min = e.nas_min, l.security_min = e.security_min",
    "divert": "SET l.diverted = true",
    "cancel": "SET l.cancelled = true, l.cancel_code = e.cancel_code",
}
UPDATE_REPLAY = ("MATCH (r:Replay) SET r.seq = $seq, r.sim_until = localdatetime($until), r.wall_ms = $w, "
                 "r.done = $done")


# ---------------------------------------------------------------- time helpers

def _iso(m):
    """Minutes since graph.EPOCH -> naive UTC ISO string."""
    return (graph.EPOCH + dt.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%S")


def _hhmm(m):
    return _iso(m)[11:16]


def _ms():
    return int(time.time() * 1000)


def window(day, start=None, end=None):
    """The replay window as naive UTC ISO strings: default <day>T09:00:00 to <day+1>T10:00:00."""
    nxt = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
    return graph.to_utc_naive(start or f"{day}T09:00:00"), graph.to_utc_naive(end or f"{nxt}T10:00:00")


# ---------------------------------------------------------------- the store guard

def guard_copy(into):
    """A replay target is a new directory store outside the committed stores: never an .rl, never an existing path,
    never under bundles/ or stores/days/ (resolved first, so a symlink cannot slip past)."""
    p = Path(into).expanduser().resolve()
    root = ROOT.resolve()
    if p.suffix == ".rl":
        raise SystemExit(f"--into {into}: live follow needs a directory store (relate serve --read-only=live refuses "
                         f".rl files); pick a directory such as stores/live/<run>")
    if any(p == b or b in p.parents for b in (root / "bundles", root / "stores" / "days")):
        raise SystemExit(f"--into {into}: refusing to write into a committed store (bundles/, stores/days/)")
    if p.exists():
        raise SystemExit(f"--into {into}: exists; a replay never overwrites a store, pick another --into")
    return p


# ---------------------------------------------------------------- blanking and events (pure)

def _times(leg):
    """(sched dep, sched arr, actual dep, actual arr) in minutes; a missing actual time is scheduled + delay."""
    sdep, sarr = graph._mins(leg.get("sched_dep_utc")), graph._mins(leg.get("sched_arr_utc"))
    dep = graph._mins(leg["dep_utc"]) if leg.get("dep_utc") else (
        sdep + leg["dep_delay"] if sdep is not None and leg.get("dep_delay") is not None else None)
    arr = graph._mins(leg["arr_utc"]) if leg.get("arr_utc") else (
        sarr + leg["arr_delay"] if sarr is not None and leg.get("arr_delay") is not None else None)
    return sdep, sarr, dep, arr


def known_at(leg, start):
    """The leg's outcome fields as known at `start` (05 §9 mask_leg; an unknown cancellation is false, a diversion is
    known only at the scheduled arrival)."""
    m = graph.mask_leg(leg, start)
    sarr = graph._mins(leg.get("sched_arr_utc"))
    out = {k: m.get(k) for k in FIELDS}
    if leg.get("diverted") is not None:
        out["diverted"] = bool(leg["diverted"]) and sarr is not None and sarr <= graph._mins(start)
    return out


def blank_rows(legs, start):
    """One row per leg with an outcome not known at `start`: its id and every outcome field as known then."""
    rows = []
    for leg in legs:
        k = known_at(leg, start)
        if any(k[f] != leg.get(f) for f in FIELDS):
            rows.append({"id": leg["id"], **k})
    return rows


def replay_events(legs, start, end):
    """Every outcome revealed in [start, end]: dep at the actual departure, arr at the actual arrival (with the five
    BTS cause fields), divert at the scheduled arrival, cancel at the scheduled departure (BTS has no cancellation
    time); sorted by (time, dep < arr < divert < cancel, leg id). Each event is (minute, kind, row)."""
    s, e = graph._mins(start), graph._mins(end)
    out = []
    for leg in legs:
        sdep, sarr, dep, arr = _times(leg)
        lid = leg["id"]
        if dep is not None and leg.get("dep_delay") is not None:
            out.append((dep, "dep", {"id": lid, "dep_utc": _iso(dep), "dep_delay": leg["dep_delay"]}))
        if arr is not None and leg.get("arr_delay") is not None:
            out.append((arr, "arr", {"id": lid, "arr_utc": _iso(arr), "arr_delay": leg["arr_delay"],
                                     **{c: leg.get(c) for c in CAUSES}}))
        if leg.get("diverted") and sarr is not None:
            out.append((sarr, "divert", {"id": lid}))
        if leg.get("cancelled") and sdep is not None:
            out.append((sdep, "cancel", {"id": lid, "cancel_code": leg.get("cancel_code")}))
    out = [x for x in out if s <= x[0] <= e]
    out.sort(key=lambda x: (x[0], KINDS.index(x[1]), x[2]["id"]))
    return out


def steps(start, end, step_min=STEP_MIN):
    """The commits: step i (seq i + 1) applies the events in [start + i*step, start + (i+1)*step); the last step is
    the first whose successor starts past `end` (its done flag). Yields (seq, lo, hi, sim_until, done) in minutes."""
    s, e = graph._mins(start), graph._mins(end)
    i = 0
    while s + i * step_min <= e:
        lo, hi = s + i * step_min, s + (i + 1) * step_min
        yield i + 1, lo, hi, min(hi, e), hi > e
        i += 1


def bucket(events, start, end, step_min=STEP_MIN):
    """events grouped by step: [(seq, sim_until, done, [events])]."""
    out, j = [], 0
    for seq, lo, hi, until, done in steps(start, end, step_min):
        batch = []
        while j < len(events) and events[j][0] < hi:
            batch.append(events[j])
            j += 1
        out.append((seq, until, done, batch))
    return out


# ---------------------------------------------------------------- the knock-on rule (pure)

def _late_of(seed):
    return seed["arr_delay"] if seed.get("arr_delay") is not None else seed.get("dep_delay")


def knock_on(seed, flagged, now, table=None, late=LATE_MIN):
    """The legs a seed's delay reaches, as live_changed.cypher returns it (`downstream` in hop order). The carry
    starts at the seed's arrival delay once landed, else its departure delay; each turn passes
    max(0, max(0, carry) - max(0, gap - min_turn)) (graph.attribute's slack rule, min turn keyed on the departing
    leg). The walk stops at a leg already departed or cancelled, or when the carry drops under `late`; a cancelled
    seed flags only the next leg. A leg is flagged once per run (`flagged`, updated in place: leg id -> flag).
    Returns the new flags (possibly empty); `now` is the commit's sim_until in minutes."""
    table = table or graph.min_turn_table()
    out = []
    down = sorted(seed.get("downstream") or [], key=lambda d: d["hops"])

    def flag(d, carried, reason):
        if d["leg_id"] in flagged:
            return
        sched = graph._mins(d["sched_dep_utc"])
        f = {"leg_id": d["leg_id"], "flight": f"{d['carrier']}{d['flight']}", "origin": d["origin"],
             "dest": d["dest"], "sched_dep_utc": d["sched_dep_utc"], "carried_min": carried, "reason": reason,
             "lead_min": sched - now, "at": _iso(now), "seed": seed["leg_id"]}
        flagged[d["leg_id"]] = f
        out.append(f)

    if seed.get("cancelled"):
        d = next((x for x in down if x["hops"] == 1), None)
        if d is not None and d.get("dep_delay") is None and not d.get("cancelled"):
            flag(d, None, "inbound cancelled")
        return out
    carry = _late_of(seed)
    for d in down:
        if d.get("dep_delay") is not None or d.get("cancelled"):
            break
        mt = graph.min_turn_for(table, d["carrier"], d["origin"])
        carry = max(0, max(0, carry) - max(0, d["gap_min"] - mt))
        if carry < late:
            break
        flag(d, carry, "late inbound")
    return out


def _signed(n):
    return f"+{n}" if n >= 0 else str(n)


def _ahead(lead):
    return "overdue" if lead < 0 else f"{lead // 60} h {lead % 60:02d} min ahead"


def alert_text(seed, flags, now):
    """`[HH:MMZ] <flight> <o>→<d> <cancelled (C) | arrived +N | departed +N> -> <leg> sched HH:MMZ <+N carried |
    inbound cancelled> (<H h MM min ahead | overdue>); ...`"""
    if seed.get("cancelled"):
        what = f"cancelled ({seed.get('cancel_code')})"
    elif seed.get("arr_delay") is not None:
        what = f"arrived {_signed(seed['arr_delay'])}"
    else:
        what = f"departed {_signed(seed['dep_delay'])}"
    parts = [f"{f['flight']} {f['origin']}→{f['dest']} sched {_hhmm(graph._mins(f['sched_dep_utc']))}Z "
             f"{'inbound cancelled' if f['carried_min'] is None else _signed(f['carried_min']) + ' carried'} "
             f"({_ahead(f['lead_min'])})" for f in flags]
    return (f"[{_hhmm(now)}Z] {seed['carrier']}{seed['flight']} {seed['origin']}→{seed['dest']} {what} -> "
            + "; ".join(parts))


# ---------------------------------------------------------------- the in-memory replay (no store writes)

def load_day(db, day):
    """Every leg the replay of `day` reads (dated day-1 .. day+2) and NEXT_ON_TAIL next-leg links {a: (b, gap)}."""
    d = dt.date.fromisoformat(day)
    lo, hi = (d - dt.timedelta(days=1)).isoformat(), (d + dt.timedelta(days=2)).isoformat()
    legs = graph.run(db, "slice_legs", {"lo": lo, "hi": hi})
    links = {r["a"]: (r["b"], r["gap"]) for r in graph.run(db, "slice_links", {"lo": lo, "hi": hi})}
    return legs, links


def _seed_rows(state, links, ids, late=LATE_MIN):
    """live_changed.cypher over the in-memory state, for the legs `ids` changed in the commit."""
    rows = []
    for lid in sorted(ids):
        l = state[lid]
        if not (l.get("cancelled") or (_late_of(l) is not None and _late_of(l) >= late)):
            continue
        down, cur = [], lid
        for h in range(1, MAX_HOPS + 1):
            if cur not in links:
                break
            cur, gap = links[cur]
            x = state[cur]
            down.append({"hops": h, "leg_id": cur, "carrier": x["carrier"], "flight": x["flight"],
                         "origin": x["origin"], "dest": x["dest"], "sched_dep_utc": x["sched_dep_utc"],
                         "gap_min": gap, "dep_delay": x.get("dep_delay"), "arr_delay": x.get("arr_delay"),
                         "cancelled": x.get("cancelled")})
        rows.append({**{k: l.get(k) for k in ("carrier", "flight", "origin", "dest", "sched_dep_utc", "dep_delay",
                                              "arr_delay", "cancelled", "cancel_code")},
                     "leg_id": lid, "downstream": down})
    return rows


def simulate(legs, links, start, end, step_min=STEP_MIN, until=None, table=None):
    """The watcher's alerts over the replay, computed in memory: the store blanked at `start`, each step's events
    applied, seeds and knock-on read after every commit (one commit per poll). With `until`, only commits whose
    sim_until <= until (a point-in-time view: nothing revealed after it is read). Returns {alerts, flagged, commits}."""
    table = table or graph.min_turn_table()
    state = {l["id"]: dict(l) for l in legs}
    for r in blank_rows(legs, start):
        state[r["id"]].update({k: v for k, v in r.items() if k != "id"})
    events = replay_events(legs, start, end)
    flagged, alerts, last = {}, [], 0
    for seq, now, done, batch in bucket(events, start, end, step_min):
        if until is not None and now > graph._mins(until):
            break
        changed = set()
        for _, kind, row in batch:
            leg = state[row["id"]]
            leg.update({k: v for k, v in row.items() if k != "id"})
            if kind == "divert":
                leg["diverted"] = True
            elif kind == "cancel":
                leg["cancelled"] = True
            changed.add(row["id"])
        for seed in _seed_rows(state, links, changed):
            flags = knock_on(seed, flagged, now, table)
            if flags:
                alerts.append({"at": _iso(now), "seq": seq, "seed": seed["leg_id"], "flags": flags,
                               "text": alert_text(seed, flags, now)})
        last = seq
    return {"alerts": alerts, "flagged": flagged, "commits": last + 1}


def knock_on_alerts(db, day, at, leg_id=None, limit=20, step_min=STEP_MIN):
    """What the watcher would have flagged by `at` on a replay of `day` from its default start (07 §5): read-only,
    each commit read as the store stood at its own sim_until (nothing revealed after `at` is used), no writes.
    leg_id keeps only the alerts that flagged or were seeded by that leg; the latest `limit` alerts are returned."""
    start, end = window(day)
    at = graph.to_utc_naive(at)
    graph.require_date(db, day)
    legs, links = load_day(db, day)
    r = simulate(legs, links, start, min(at, end), step_min, until=at)
    alerts = [a for a in r["alerts"] if leg_id is None or a["seed"] == leg_id
              or any(f["leg_id"] == leg_id for f in a["flags"])]
    shown = alerts[-int(limit):] if limit else alerts
    return {"day": day, "at": at, "replay_start": start, "commits_read": r["commits"] - 1,
            "alerts_total": len(r["alerts"]), "legs_flagged": len(r["flagged"]), "matching": len(alerts),
            "alerts": [{"at": a["at"], "seed": a["seed"], "text": a["text"],
                        "flags": [{k: f[k] for k in ("leg_id", "reason", "carried_min", "lead_min")} for f in a["flags"]]}
                       for a in shown],
            "rule": "knock-on (07 §5): the carry is the seed's arrival delay once landed, else its departure delay; "
                    "each turn passes max(0, carry - max(0, gap - min_turn)); the walk stops at a leg already departed "
                    "or cancelled, or under 15 min; a cancelled seed flags only the next leg; each leg flagged once",
            "evidence": {"cypher": ["queries/slice_legs.cypher", "queries/slice_links.cypher",
                                    "queries/live_changed.cypher"]}}


MCP_TOOL = {
    "name": "knock_on_alerts",
    "description": "Read forward: the knock-on alerts the live watcher (tailchain watch) would have raised by `at` "
                   "on a replay of `day` (replay starts <day>T09:00Z, one commit per 5 simulated minutes): each "
                   "alert names a late or cancelled seed leg and the later legs on its aircraft its delay reaches, "
                   "with minutes carried and the warning before each scheduled departure. Point-in-time: only "
                   "outcomes known by each commit are read. Optional leg_id keeps the alerts about that leg. "
                   "A replay of past data, not a live feed.",
    "inputSchema": {"type": "object", "required": ["day", "at"], "properties": {
        "day": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$", "description": "YYYY-MM-DD, the replayed day"},
        "at": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?Z?$",
               "description": "UTC instant, e.g. 2026-09-21T21:30:00"},
        "leg_id": {"type": "string", "description": "optional leg id <date>:<carrier>:<flight>:<origin>"},
        "limit": {"type": "integer", "default": 20, "description": "most recent alerts returned (0 = all)"}}},
    "annotations": {"readOnlyHint": True},
}


def mcp_handler(db, args):
    return knock_on_alerts(db, str(args["day"]), str(args["at"]), args.get("leg_id") or None,
                           int(args.get("limit", 20)))


# ---------------------------------------------------------------- the writer (tailchain replay)

def _clone(src, into):
    """relate clone src into a sibling temp directory, then rename: the target's manifest.json appears only when
    the clone is complete (the watcher waits for it)."""
    tmp = into.with_name(into.name + ".cloning")
    if tmp.exists():
        raise SystemExit(f"replay: {tmp} exists (an interrupted replay?); remove it first")
    into.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([str(RELATE), "clone", str(src), str(tmp)], capture_output=True, text=True,
                       env={**os.environ, "RELATE_TELEMETRY": "off"})
    if p.returncode:
        raise SystemExit(f"replay: relate clone failed: {p.stderr.strip() or p.stdout.strip()}")
    os.rename(tmp, into)


def default_source(day):
    from tailchain import cli
    p = ROOT / "stores" / "days" / f"{day}.rl"
    return p if p.exists() else cli.resolve_store(None, day)


def replay(day, into, from_store=None, start=None, end=None, speed=SPEED, step_min=STEP_MIN, out=print):
    """Clone the source into the directory store `into`, blank what was not known at `start`, then commit the
    events step by step (07 §5). Returns the last seq."""
    from tailchain import cli
    shown = cli._rel(into) if Path(into).is_absolute() else str(into).rstrip("/")
    into = guard_copy(into)
    src = Path(from_store) if from_store else default_source(day)
    if not src.exists():
        raise SystemExit(f"replay: no store {src}")
    if not RELATE.exists():
        raise SystemExit("replay: tools/relate missing; run scripts/get-relate-cli.sh")
    start, end = window(day, start, end)
    _clone(src, into)
    conn = relate.connect(str(into))
    try:
        conn.autocommit = False
        cur = conn.cursor()
        cur.execute(graph.statement("slice_legs"), {"lo": "0001-01-01", "hi": "9999-12-31"})
        legs = [{k: graph._plain(v) for k, v in r.items()} for r in cur.fetchall()]
        rows = blank_rows(legs, start)
        for i in range(0, len(rows), BLANK_BATCH):
            cur.execute(BLANK, {"rows": rows[i:i + BLANK_BATCH]})
        cur.execute(CREATE_REPLAY, {"day": day, "start": start, "end": end, "step": step_min, "w": _ms()})
        conn.commit()
        events = replay_events(legs, start, end)
        out(f"{shown}: {len(rows)} legs blanked at {start}; replaying {len(events)} events to {end}")
        t0 = time.monotonic()
        seq = 0
        for seq, until, done, batch in bucket(events, start, end, step_min):
            if speed:
                wait = t0 + seq * step_min * 60 / speed - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
            c0 = time.monotonic()
            for kind in KINDS:
                ev = [row for _, k, row in batch if k == kind]
                if ev:
                    cur.execute(f"UNWIND $rows AS e MATCH (l:Leg {{id: e.id}}) {APPLY[kind]}, l.seq = $seq",
                                {"rows": ev, "seq": seq})
            cur.execute(UPDATE_REPLAY, {"seq": seq, "until": _iso(until), "w": _ms(), "done": done})
            conn.commit()
            out(f"seq {seq} sim {_hhmm(until)}Z {len(batch)} events {round((time.monotonic() - c0) * 1000)} ms")
        return seq
    finally:
        conn.close()


# ---------------------------------------------------------------- scoring and the baseline

def _median(xs):
    return statistics.median(xs) if xs else None


def _right(t):
    return bool(t and (t.get("cancelled") or (t.get("dep_delay") is not None and t["dep_delay"] >= LATE_MIN)))


def base_rate(truth, day):
    legs = [t for t in truth.values() if t["date"] == day]
    n = sum(_right(t) for t in legs)
    return {"right": n, "legs": len(legs), "share": round(n / len(legs), 4) if legs else None}


def score(alerts, flagged, truth, day):
    """Compare the flags with what happened (truth: live_truth rows by leg id): a flag is right when the leg departed
    >= 15 late or was cancelled. For late inbound also the median of (actual departure delay - carried), the median
    warning (scheduled departure - alert time, over the legs not yet overdue) and how many were already overdue."""
    out = {"day": day, "alerts": len(alerts), "legs_flagged": len(flagged), "base_rate": base_rate(truth, day)}
    for reason, key in (("late inbound", "late_inbound"), ("inbound cancelled", "inbound_cancelled")):
        fs = [f for f in flagged.values() if f["reason"] == reason]
        right = sum(_right(truth.get(f["leg_id"])) for f in fs)
        row = {"legs": len(fs), "right": right, "share": round(right / len(fs), 4) if fs else None}
        if reason == "late inbound":
            row["median_error_min"] = _median([truth[f["leg_id"]]["dep_delay"] - f["carried_min"] for f in fs
                                               if truth.get(f["leg_id"]) and truth[f["leg_id"]]["dep_delay"] is not None])
            row["median_lead_min"] = _median([f["lead_min"] for f in fs if f["lead_min"] >= 0])  # not yet overdue
            row["overdue"] = sum(f["lead_min"] < 0 for f in fs)
        out[key] = row
    return out


def truth_rows(db):
    return {r["leg_id"]: r for r in graph.run(db, "live_truth")}


def _block(rows, truth):
    """legs, right, share; known ahead (the flag known at or before the leg's scheduled departure) and the share
    right among those."""
    right = sum(_right(truth.get(r["leg_id"])) for r in rows)
    ahead = [r for r in rows if r["known_at"] is not None and r["known_at"] <= r["sched_dep_utc"]]
    ahead_right = sum(_right(truth.get(r["leg_id"])) for r in ahead)
    return {"legs": len(rows), "right": right, "share": round(right / len(rows), 4) if rows else None,
            "known_ahead": len(ahead), "known_ahead_right": ahead_right,
            "known_ahead_share_right": round(ahead_right / len(ahead), 4) if ahead else None}


def baseline(db, day, watch=None):
    """Exploratory, not pre-registered (added after the watch result was known): flag every leg dated `day` whose
    inbound (NEXT_ON_TAIL) arrived >= 15 late ('late inbound') or was cancelled ('inbound cancelled')
    (live_baseline.cypher), scored like the watch, each reason on its own."""
    truth = truth_rows(db)
    rows = graph.run(db, "live_baseline", {"day": day, "late": LATE_MIN})
    out = {"day": day, "rule": "exploratory, not pre-registered: flag every leg whose inbound (NEXT_ON_TAIL) arrived "
                               ">= 15 min late or was cancelled; added after the watch result was known",
           "late_inbound": _block([r for r in rows if r["reason"] == "late inbound"], truth),
           "inbound_cancelled": _block([r for r in rows if r["reason"] == "inbound cancelled"], truth),
           "base_rate": base_rate(truth, day), "watch": None}
    if watch:
        li = watch["late_inbound"]
        out["watch"] = {"late_inbound_legs": li["legs"], "right": li["right"], "share": li["share"]}
    return out


def _pct(n, d):
    return f"{n / d:.1%}" if d else "n/a"


def baseline_text(b, out_path):
    br = b["base_rate"]
    li = b["late_inbound"]
    text = (f"wrote {out_path}: after any late inbound {li['legs']} legs, {_pct(li['right'], li['legs'])} right "
            f"({_pct(li['known_ahead_right'], li['known_ahead'])} of those known ahead)")
    if b["watch"]:
        w = b["watch"]
        text += f"; the watch {w['late_inbound_legs']} legs, {_pct(w['right'], w['late_inbound_legs'])}"
    return text + f"; base rate {_pct(br['right'], br['legs'])}"


# ---------------------------------------------------------------- the watcher (tailchain watch)

class LiveServer:
    """`relate serve --database <dir> --read-only=live --http <free loopback port>`, queried over HTTP Query API v2
    with a one-off password passed in RELATE_AUTH (never on the command line). Never drive `relate query` line by
    line: with no statement it reads stdin to EOF (14 §7)."""

    def __init__(self, path, wait_s=30):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        auth = f"tailchain:{secrets.token_urlsafe(18)}"
        self.header = "Basic " + base64.b64encode(auth.encode()).decode()
        self.url = f"http://127.0.0.1:{self.port}/db/neo4j/query/v2"
        env = {**os.environ, "RELATE_TELEMETRY": "off", "RELATE_AUTH": auth}
        self.proc = subprocess.Popen([str(RELATE), "serve", "--database", str(path), "--read-only=live",
                                      "--http", str(self.port)], env=env, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True)
        deadline = time.monotonic() + wait_s
        while True:
            if self.proc.poll() is not None:
                raise SystemExit(f"watch: relate serve exited: {self.proc.stdout.read().strip()}")
            try:
                self.query("RETURN 1 AS ok")
                return
            except (urllib.error.URLError, ConnectionError, OSError):
                if time.monotonic() > deadline:
                    self.close()
                    raise SystemExit(f"watch: relate serve did not answer on 127.0.0.1:{self.port} in {wait_s} s")
                time.sleep(0.05)

    def query(self, text, params=None):
        req = urllib.request.Request(self.url, data=json.dumps({"statement": text, "parameters": params or {}}).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": self.header})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"relate serve: HTTP {e.code}: {e.read().decode(errors='replace')[:500]}") from None
        if body.get("errors"):
            raise RuntimeError(f"relate serve: {body['errors']}")
        data = body["data"]
        return [dict(zip(data["fields"], v)) for v in data["values"]]

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()


def _num(x):
    return "n/a" if x is None else f"{round(x, 1):g}"


def _p95(xs):
    return sorted(xs)[max(0, -(-95 * len(xs) // 100) - 1)] if xs else None


def lag_stats(lags, polls):
    return {"lag_ms": {"median": _median(lags), "p95": _p95(lags), "max": max(lags) if lags else None,
                       "n": len(lags)},
            "poll_ms_median": round(_median(polls), 1) if polls else None}


def summary_text(n_alerts, n_legs, commits, stats):
    lag = stats["lag_ms"]
    return (f"{n_alerts} alerts ({n_legs} legs) over {commits} commits; write-to-visible lag median "
            f"{_num(lag['median'])} ms, p95 {_num(lag['p95'])} ms, max {_num(lag['max'])} ms (n={lag['n']}); "
            f"poll median {_num(stats['poll_ms_median'])} ms")


def score_text(s, out_path):
    li, ic, br = s["late_inbound"], s["inbound_cancelled"], s["base_rate"]
    return (f"wrote {out_path}: {s['alerts']} alerts, {s['legs_flagged']} legs flagged; late inbound {li['legs']} legs, "
            f"{_pct(li['right'], li['legs'])} right, median warning {_num(li['median_lead_min'])} min, "
            f"{li['overdue']} overdue; inbound cancelled {ic['legs']} legs, {_pct(ic['right'], ic['legs'])}; "
            f"base rate {_pct(br['right'], br['legs'])} ({br['right']} of {br['legs']})")


def commit_time(status, seq):
    """Simulated minute commit `seq` was complete up to (steps(): start + seq*step, capped at end), from the
    Replay row; the row's own sim_until for the latest commit or for a store written before step_min was kept."""
    if status.get("step_min") is None or seq >= status["seq"]:
        return graph._mins(status["sim_until"])
    return min(graph._mins(status["start"]) + seq * status["step_min"], graph._mins(status["end"]))


def watch(live_dir, interval=0.2, duration=None, do_score=False, truth=None, score_out=None, out=print):
    """Follow a replay store (07 §5): poll live_status every `interval` s; on a new seq read the commit's seeds
    (live_changed) and print the knock-on alerts; stop when the writer is done (or after `duration` s). Returns
    the run as a dict (alerts, flagged, commits, stats)."""
    d = Path(live_dir)
    t_end = time.monotonic() + duration if duration else None
    while not (d / "manifest.json").exists():
        if t_end and time.monotonic() > t_end:
            raise SystemExit(f"watch: no store at {live_dir} after {duration} s")
        time.sleep(interval)
    if not RELATE.exists():
        raise SystemExit("watch: tools/relate missing; run scripts/get-relate-cli.sh")
    table = graph.min_turn_table()
    srv = LiveServer(d)
    last, day, done, start = None, None, False, None
    alerts, flagged, lags, polls = [], {}, [], []
    try:
        while not done:
            p0, wall = time.monotonic(), _ms()
            st = srv.query(graph.statement("live_status"))
            if st:
                r = st[0]
                day, seq = r["day"], r["seq"]
                if last is None or seq > last:
                    # One commit per query: a backlog (watch started after the replay) never builds one huge value,
                    # and each alert's "ahead" runs from the commit that caused it, not from when it was first read.
                    for q in range((last or 0) + 1, seq + 1):
                        now = commit_time(r, q)
                        rows = srv.query(graph.statement("live_changed"), {"c": q - 1, "s": q, "late": LATE_MIN})
                        for seed in rows:
                            flags = knock_on(seed, flagged, now, table)
                            if flags:
                                a = {"at": _iso(now), "seq": q, "seed": seed["leg_id"],
                                     "legs": [f["leg_id"] for f in flags], "text": alert_text(seed, flags, now)}
                                alerts.append(a)
                                out(a["text"])
                    if last is not None:  # the first commit seen is not counted
                        lags.append(wall - r["wall_ms"])
                    last = seq
                done = bool(r["done"]) and seq == last
            polls.append((time.monotonic() - p0) * 1000)
            if t_end and time.monotonic() > t_end:
                break
            if not done:
                time.sleep(max(0.0, interval - (time.monotonic() - p0)))
    finally:
        srv.close()
    stats = lag_stats(lags, polls)
    commits = (last or 0) + 1 if last is not None else 0
    out(summary_text(len(alerts), len(flagged), commits, stats))
    run = {"alerts": alerts, "flagged": flagged, "commits": commits, "stats": stats, "day": day, "done": done}
    if do_score and day:
        run["score"] = write_score(run, live_dir, truth, score_out, out)
    return run


def write_score(run, live_dir, truth=None, score_out=None, out=print):
    from tailchain import cli
    day = run["day"]
    src = Path(truth) if truth else default_source(day)
    db = graph.open_store(src)
    try:
        s = score(run["alerts"], run["flagged"], truth_rows(db), day)
    finally:
        db.close()
    s.update(truth=cli._rel(src), commits=run["commits"], complete=run["done"], **run["stats"],
             rule="a flag is right when the leg departed >= 15 min late or was cancelled (live_truth.cypher); "
                  "base rate: the same share over every leg dated the day",
             alert_list=[{k: a[k] for k in ("at", "seed", "legs", "text")} for a in run["alerts"]])
    path = Path(score_out) if score_out else Path(live_dir) / "alert_quality.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n")
    out(score_text(s, cli._rel(path)))
    return s


# ---------------------------------------------------------------- CLI (registered from tailchain/commands.py)

def cmd_replay(args):
    replay(args.day, args.into, args.from_store, args.start, args.end, args.speed, args.step_min)
    return 0


def cmd_watch(args):
    run = watch(args.live, args.interval, args.duration, args.score, args.truth, args.score_out)
    return 0 if run["done"] or args.duration else 1


def cmd_baseline(args):
    from tailchain import cli
    db = graph.open_store(cli.resolve_store(args.store, args.day))
    try:
        graph.require_date(db, args.day)
        wpath = Path(args.watch) if args.watch else ROOT / "results" / "live_alert_quality.json"
        w = json.loads(wpath.read_text()) if wpath.exists() else None
        b = baseline(db, args.day, w)
    finally:
        db.close()
    path = Path(args.out or ROOT / "results" / "live_baseline.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(b, indent=2) + "\n")
    print(json.dumps(b, indent=2) if args.json else baseline_text(b, cli._rel(path)))
    return 0


def register(sub, common):
    r = sub.add_parser("replay", help="live replay writer: commit a day's events step by step into a directory store")
    r.add_argument("--day", required=True)
    r.add_argument("--into", required=True, help="a new directory store, e.g. stores/live/hero")
    r.add_argument("--from-store", help="source store (default stores/days/<day>.rl, else the demo bundle)")
    r.add_argument("--start", help="UTC (default <day>T09:00)")
    r.add_argument("--end", help="UTC (default <day+1>T10:00)")
    r.add_argument("--speed", type=float, default=SPEED, help="simulated seconds per real second (0 = no waiting)")
    r.add_argument("--step-min", type=int, default=STEP_MIN)
    r.set_defaults(fn=cmd_replay)
    w = sub.add_parser("watch", help="follow a live replay store and print knock-on alerts")
    w.add_argument("--live", required=True)
    w.add_argument("--interval", type=float, default=0.2)
    w.add_argument("--duration", type=float, help="stop after this many seconds")
    w.add_argument("--score", action="store_true", help="score the alerts against the un-replayed store")
    w.add_argument("--truth", help="the store with the real outcomes (default stores/days/<day>.rl, else demo)")
    w.add_argument("--score-out", help="default <live>/alert_quality.json (gitignored); write results/live_alert_quality.json only when passed explicitly")
    w.set_defaults(fn=cmd_watch)
    b = common(sub.add_parser("baseline", help="exploratory trivial rule for the live alerts (flag after any late "
                                               "inbound)"))
    b.add_argument("--day", default="2026-09-21")
    b.add_argument("--watch", help="the watch's score file (default results/live_alert_quality.json)")
    b.add_argument("--out", help="default results/live_baseline.json")
    b.set_defaults(fn=cmd_baseline)
