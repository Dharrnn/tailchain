"""The generic engine (17 section 2): a resource moves through jobs with slack between them; delay passes along the
sequence and is traced back to the job that started it. Schema, link rule, store writer and the three statements."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parent.parent
QUERIES = Path(__file__).resolve().parent / "queries"
CLASSES = ("controllable", "not_controllable", "unknown", "inherited")
EPOCH = dt.datetime(2000, 1, 1)


# ---------------------------------------------------------------- time and links

def mins(a, b):
    """Whole minutes from ISO time a to b, each floored to the minute first."""
    def m(x):
        t = x if isinstance(x, dt.datetime) else dt.datetime.fromisoformat(str(x).replace("Z", ""))
        return int((t - EPOCH).total_seconds() // 60)
    return m(b) - m(a)


def link(jobs, min_turn, gap=(0, 1440)):
    """The default rotation rule. Per resource, jobs sorted by (sched_start, id); consecutive a->b link when
    a.location_to == b.location_from and the scheduled gap lies in `gap`. A pair shared by several resources is one
    link whose resource is the sorted resources joined by '+'. Returns (links, dropped)."""
    by_res, pairs, dropped = {}, {}, 0
    for j in jobs:
        for r in (j["resources"] or []):
            by_res.setdefault(r, []).append(j)
    for r in sorted(by_res):
        seq = sorted(by_res[r], key=lambda j: (j["sched_start"], j["id"]))
        for a, b in zip(seq, seq[1:]):
            g = mins(a["sched_end"], b["sched_start"])
            if a["location_to"] == b["location_from"] and gap[0] <= g <= gap[1]:
                pairs.setdefault((a["id"], b["id"]), (a, b, g, []))[3].append(r)
            else:
                dropped += 1
    links = [{"a": a["id"], "b": b["id"], "resource": "+".join(sorted(rs)), "gap_min": g,
              "slack_min": g - min_turn(b)} for (a, b, g, rs) in pairs.values()]
    links.sort(key=lambda x: (x["a"], x["b"]))
    return links, dropped


# ---------------------------------------------------------------- the store

def _cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%dT%H:%M:%S")
    return v


def _csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        n = 0
        for r in rows:
            w.writerow([_cell(c) for c in r])
            n += 1
    return n


AFTER = [
    "MATCH (l:Location) WHERE l.lat IS NOT NULL SET l.loc = point({latitude: l.lat, longitude: l.lon})",
    "MATCH (l:Location) REMOVE l.lat, l.lon",
]
INDEXES = [
    "CREATE INDEX job_id IF NOT EXISTS FOR (j:Job) ON (j.id)",
    "CREATE INDEX job_resource IF NOT EXISTS FOR (j:Job) ON (j.resource)",
    "CREATE INDEX resource_id IF NOT EXISTS FOR (r:Resource) ON (r.id)",
    "CREATE INDEX location_id IF NOT EXISTS FOR (l:Location) ON (l.id)",
    "CREATE POINT INDEX location_loc IF NOT EXISTS FOR (l:Location) ON (l.loc)",
    "CREATE INDEX cause_code IF NOT EXISTS FOR (c:CauseClass) ON (c.code)",
]
DOMAIN_CREATE = ("CREATE (:Domain {name: $d.name, threshold: $d.threshold, heavy: $d.heavy, window: $d.window, "
                 "source: $d.source, licence: $d.licence, notes: $d.notes})")


def write_store(path, domain, causes, locations, jobs, links, resource_kind):
    """Write the generic store at `path` (any existing file is deleted). causes: [{code, class, label, rank}];
    locations: [{id, name, lat, lon}]; jobs: dicts with the Job fields plus `resources` (list); links as from link().
    Returns the row count per file plus bytes."""
    for c in causes:
        if c["class"] not in CLASSES:
            raise ValueError(f"cause class {c['class']!r} outside {CLASSES}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        subprocess.run(["rm", "-rf", str(path)], check=True)
    counts = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        counts["CauseClass"] = _csv(td / "cause.csv", ["code:ID(CauseClass)", "class", "label", "rank:int"],
                                    [(c["code"], c["class"], c["label"], c["rank"]) for c in causes])
        counts["Location"] = _csv(td / "loc.csv", ["id:ID(Location)", "name", "lat:float", "lon:float"],
                                  [(x["id"], x.get("name"), x.get("lat"), x.get("lon")) for x in locations])
        res = sorted({r for j in jobs for r in (j["resources"] or [])})
        counts["Resource"] = _csv(td / "res.csv", ["id:ID(Resource)", "kind"], [(r, resource_kind) for r in res])
        counts["Job"] = _csv(
            td / "job.csv",
            ["id:ID(Job)", "label", "resource", "location_from", "location_to", "sched_start:localdatetime",
             "sched_end:localdatetime", "start:localdatetime", "end:localdatetime", "start_delay_min:int",
             "delay_min:int", "cancelled:boolean", "cancel_cause"],
            [(j["id"], j["label"], "+".join(j["resources"]) if j["resources"] else None, j["location_from"],
              j["location_to"], j["sched_start"], j["sched_end"], j["start"], j["end"], j["start_delay_min"],
              j["delay_min"], bool(j["cancelled"]), j["cancel_cause"]) for j in jobs])
        counts["FROM"] = _csv(td / "from.csv", [":START_ID(Job)", ":END_ID(Location)"],
                              [(j["id"], j["location_from"]) for j in jobs])
        counts["TO"] = _csv(td / "to.csv", [":START_ID(Job)", ":END_ID(Location)"],
                            [(j["id"], j["location_to"]) for j in jobs])
        counts["USES"] = _csv(td / "uses.csv", [":START_ID(Job)", ":END_ID(Resource)"],
                              [(j["id"], r) for j in jobs for r in (j["resources"] or [])])
        counts["CAUSE"] = _csv(td / "cause_rel.csv", [":START_ID(Job)", ":END_ID(CauseClass)", "minutes:int"],
                               [(j["id"], c, m) for j in jobs for c, m in sorted(j["causes"].items()) if m > 0])
        counts["NEXT_ON_RESOURCE"] = _csv(
            td / "next.csv", [":START_ID(Job)", ":END_ID(Job)", "resource", "gap_min:int", "slack_min:int"],
            [(x["a"], x["b"], x["resource"], x["gap_min"], x["slack_min"]) for x in links])
        binary = os.environ.get("RELATE_BIN") or str(ROOT / "tools" / "relate")
        cmd = [binary, "import", "--database", str(path), "--on-error", "fail", "--json",
               "--nodes", f"CauseClass={td/'cause.csv'}", "--nodes", f"Location={td/'loc.csv'}",
               "--nodes", f"Resource={td/'res.csv'}", "--nodes", f"Job={td/'job.csv'}",
               "--relationships", f"FROM={td/'from.csv'}", "--relationships", f"TO={td/'to.csv'}",
               "--relationships", f"USES={td/'uses.csv'}", "--relationships", f"CAUSE={td/'cause_rel.csv'}",
               "--relationships", f"NEXT_ON_RESOURCE={td/'next.csv'}"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"relate import failed ({r.returncode}): {r.stderr or r.stdout}")
    db = relate.connect(str(path))
    cur = db.cursor()
    for q in AFTER:
        cur.execute(q)
    d = {k: domain.get(k) for k in ("name", "threshold", "heavy", "window", "source", "licence", "notes")}
    cur.execute(DOMAIN_CREATE, {"d": d})
    for q in INDEXES:
        cur.execute(q)
    db.commit()
    db.close()
    p = Path(path)
    counts["bytes"] = p.stat().st_size if p.is_file() else sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    return counts


# ---------------------------------------------------------------- the statements

def connect(store, read_only=True):
    db = relate.connect(str(store), read_only=read_only)
    db.statement_timeout = 120
    return db


@lru_cache(maxsize=None)
def statement(name):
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


def _rows(db, text, params):
    cur = db.cursor()
    cur.execute(text, params)
    return [{k: _plain(v) for k, v in r.items()} for r in cur.fetchall()]


def domain(db):
    rows = _rows(db, "MATCH (d:Domain) RETURN d.name AS name, d.threshold AS threshold, d.heavy AS heavy, "
                     "d.window AS window, d.source AS source, d.licence AS licence, d.notes AS notes", {})
    return rows[0]


def run(db, name, **params):
    d = domain(db)
    base = {"threshold": d["threshold"], "heavy": d["heavy"], "window": d["window"]}
    text = statement(name)
    # a statement takes only the parameters it names
    full = {**base, **params}
    return _rows(db, text, {k: v for k, v in full.items() if f"${k}" in text})


def why(db, id, as_of=None):
    rows = run(db, "root_cause", id=id, as_of=as_of)
    return rows[0] if rows else {"id": id, "decision": None, "found": False}


def blast(db, id):
    rows = run(db, "blast", id=id)
    return rows[0] if rows else None


def cascade(db):
    return run(db, "cascade_multiplier")


def report(db, example):
    d = domain(db)
    cur = db.cursor()
    cur.execute("MATCH (j:Job) RETURN j.id AS id")
    ids = [r["id"] for r in cur.fetchall()]
    decisions, rules = {}, {}
    for i in ids:
        w = why(db, i)
        decisions[w["decision"]] = decisions.get(w["decision"], 0) + 1
        k = w.get("rule") or "none"
        rules[k] = rules.get(k, 0) + 1
    w = why(db, example)
    root = w.get("root_id") or example
    return {"domain": d, "jobs": len(ids), "decisions": decisions, "rules": rules, "cascade": cascade(db),
            "example": {"id": example, "why": w, "blast_from": root, "blast": blast(db, root)}}


# ---------------------------------------------------------------- text

def _d(x):
    return "cancelled" if x is None else str(x)


def format_why(w):
    if not w.get("label"):
        return f"no job {w['id']} in this store"
    head = f"{w['label']} ({w['id']}): {w['decision']}"
    if w.get("root_id"):
        head += (f"; root {w['root_id']} {w['hops']} job(s) back by rule '{w['rule']}', cause {w['cause_code']} "
                 f"({w['cause_label']}, {w['cause_class']}, {w['cause_minutes']} min)")
    chain = w.get("chain") or []
    if not chain:
        return head
    parts = [f"{c['label']} {'cancelled' if c.get('cancelled') else c['delay_min']}" for c in chain]
    return head + "\n  " + " <- ".join(parts)


def format_blast(b, id):
    if b is None:
        return f"no job {id} in this store"
    ds = b["downstream"]
    out = [f"{b['label']} ({b['id']}) delay {_d(b['delay_min']) if not b['cancelled'] else 'cancelled'}: "
           f"{len(ds)} later job(s) on its resource within 6 moves, {b['reached']} reached by its delay, "
           f"{b['knock_on_min']} knock-on min"]
    for x in ds:
        s = f"  +{x['hops']} {x['label']} delay {_d(x['delay_min'])}"
        if x["reached"]:
            s += f" passed in {x['passed_in']}, knock-on {x['knock_min']}"
        out.append(s)
    return "\n".join(out)


def format_cascade(rows):
    return "\n".join(f"{r['cause_class']}: {r['origins']} origin jobs, {r['origin_min']} min -> {r['knock_on_min']} "
                     f"min on {r['reached']} later jobs, multiplier {r['multiplier']}" for r in rows)
