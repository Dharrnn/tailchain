"""The Judgment Ledger: agents adjudicate TailChain's open Decisions in one shared, writable Relate store.

`tailchain ledger init` clones the public bundle into a directory store (stores/ledger). A directory store, not a .rl
bundle: Relate lets readers open a directory store while one writer holds it (the writer lock is its own file,
.relate.writer), where a .rl bundle locks every opener out. So agents read the ledger while another agent writes, and
writes serialise. The public bundle is only ever read.

Schema (all in the ledger, next to the whole public graph):
  (:Judgment {id, by, model, verdict, confidence, rationale, evidence_cypher, at, seq, commit, decision_id})-[:ON]->(:Decision)
  (:Judgment)-[:CITES_LEG {role}]->(:Leg)        the legs the agent relied on (role root, chain or context)
  (:Judgment)-[:SUPERSEDES]->(:Judgment)         the same agent's revision; Judgments are never updated or deleted
  (:Claim {id, by, until, at, released_at, taken, commit})-[:ON]->(:Decision)   a lease: one agent works on it
  (:Meta {key: 'ledger', n, quorum, docket, source, created_at})                 n: the commit counter

seq is the agent's revision number on a Decision (1, 2, ...), so a Judgment's id judgment:<decision>@<by>#<seq> is the
same on a retry and MERGE makes the write idempotent; commit is the ledger's commit counter.

Every write opens the ledger writable with autocommit off, runs its checks and writes as one transaction, commits and
closes; Relate's single-writer lock serialises agents. A locked store is retried every 10 ms for up to WAIT_S (30)
seconds.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import os
import shutil
import subprocess
import time
from pathlib import Path

import relate

from tailchain import graph

# How long a write waits for Relate's writer lock. memory.py waits 10 s; here a writable open of the whole graph
# costs about 1 s and a close about 0.7 s, so a ledger transaction holds the lock about 2.5 s, and three agents kept
# it busy: commits landed about 2.5 s apart, interleaved across agents (results/ledger_summary.json, writer_lock).
# 30 s leaves headroom over the waits measured there.
WAIT_S = 30
LEASE_S = 600
VERDICTS = ("controllable", "not_controllable", "untraceable")
ROLES = ("root", "chain", "context")
MAX_RATIONALE = 2000
RELATE = graph.ROOT / "tools" / "relate"
DEFAULT_FROM = graph.ROOT / "bundles" / "demo.rl"
DEFAULT_INTO = graph.ROOT / "stores" / "ledger"
INDEXES = ("CREATE INDEX judgment_id IF NOT EXISTS FOR (j:Judgment) ON (j.id)",
           "CREATE INDEX claim_id IF NOT EXISTS FOR (c:Claim) ON (c.id)",
           "CREATE INDEX meta_key IF NOT EXISTS FOR (m:Meta) ON (m.key)")


class LedgerError(Exception):
    """A refused ledger call (unknown decision, no lease, append-only violation): nothing was written."""


def now_iso(clock=None):
    """UTC now as a fixed-width ISO string, so lease times compare as strings."""
    t = clock() if clock else dt.datetime.now(dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _plus(iso, seconds):
    t = dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ") + dt.timedelta(seconds=seconds)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- the store

def check_ledger(path):
    """A ledger must not be, or sit inside, a public store (memory.check_dir's rule) and must not be a .rl bundle
    (a bundle locks readers out while an agent writes)."""
    from tailchain import memory
    p = memory.check_dir(path)
    if p.suffix == ".rl":
        raise SystemExit(f"--ledger {path}: a ledger is a directory store; a .rl bundle locks readers out while an "
                         f"agent writes (read a compacted ledger .rl with `tailchain ledger show --ledger`)")
    return p


def _retryable(e):
    s = str(e).lower()
    return "storage locked" in s or "ambiguous legacy storage role" in s or "conflict" in s


def transaction(path, fn):
    """Run fn(cursor) as one transaction on the ledger at `path` (writable, autocommit off) and commit; a LedgerError or
    any failure rolls back. Retries a locked store or a write conflict every 10 ms for up to WAIT_S seconds; a dict
    result gains lock_wait_ms, how long this writer waited for the lock."""
    t0 = time.monotonic()
    deadline = t0 + WAIT_S
    while True:
        attempt = time.monotonic()
        try:
            conn = relate.connect(str(path))
        except Exception as e:  # noqa: BLE001
            if not _retryable(e) or time.monotonic() > deadline:
                raise
            time.sleep(0.01)
            continue
        waited = round((attempt - t0) * 1000)  # failed attempts and sleeps only, not the successful open itself
        try:
            conn.autocommit = False
            out = fn(conn.cursor())
            conn.commit()
            return {**out, "lock_wait_ms": waited} if isinstance(out, dict) else out
        except Exception as e:  # noqa: BLE001
            conn.rollback()
            if isinstance(e, LedgerError) or not _retryable(e) or time.monotonic() > deadline:
                raise
        finally:
            conn.close()
        time.sleep(0.01)


def _rows(cur, text, params=None):
    cur.execute(text, params or {})
    return [{k: graph._plain(v) for k, v in r.items()} for r in cur.fetchall()]


def sample(db, n, date):
    """n needs_judgment Decision ids about legs dated `date`, chosen by the lowest SHA-256 of the id (deterministic)."""
    ids = [r["id"] for r in graph.run_text(db, "MATCH (d:Decision {needs_judgment: true})-[:ABOUT]->(l:Leg) "
                                               "WHERE l.date = date($date) RETURN d.id AS id", {"date": date})]
    return sorted(ids, key=lambda i: hashlib.sha256(i.encode()).hexdigest())[:n]


def init(src=DEFAULT_FROM, into=DEFAULT_INTO, quorum=1, n=None, date=None, clock=None):
    """Clone the public store `src` into a writable directory store `into` and set up the ledger: its indexes, the
    Meta {key: 'ledger'} node (commit counter n = 0, quorum, and with n/date a docket of sampled Decision ids)."""
    into = check_ledger(into)
    src = Path(src)
    if into.exists():
        raise SystemExit(f"ledger init: {into} exists; pick another --into (a ledger is never overwritten)")
    if not src.exists():
        raise SystemExit(f"ledger init: no store {src}")
    into.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "RELATE_TELEMETRY": "off"}
    p = subprocess.run([str(RELATE), "clone", str(src), str(into)], capture_output=True, text=True, env=env)
    if p.returncode:
        shutil.rmtree(into, ignore_errors=True)
        raise SystemExit(f"ledger init: relate clone failed: {p.stderr.strip() or p.stdout.strip()}")
    docket = None
    if n:
        if not date:
            raise SystemExit("ledger init: --sample needs --date")
        db = graph.open_store(into)
        try:
            docket = sample(db, n, date)
        finally:
            db.close()
    source = str(src.resolve().relative_to(graph.ROOT)) if graph.ROOT in src.resolve().parents else str(src)

    def setup(cur):
        for q in INDEXES:
            cur.execute(q)
        if _rows(cur, "MATCH (m:Meta {key: 'ledger'}) RETURN m.n AS n"):
            raise LedgerError(f"{src} already holds a ledger")
        return _rows(cur, """CREATE (m:Meta {key: 'ledger', n: 0, quorum: $quorum, docket: $docket, source: $source,
                                             created_at: $now})
                             WITH m MATCH (d:Decision) RETURN count(d) AS decisions,
                             sum(CASE WHEN d.needs_judgment THEN 1 ELSE 0 END) AS open""",
                     {"quorum": int(quorum), "docket": docket, "source": source, "now": now_iso(clock)})[0]

    counts = transaction(into, setup)
    return {"ledger": str(into), "from": source, "decisions": counts["decisions"], "needs_judgment": counts["open"],
            "quorum": int(quorum), "docket": docket}


# ---------------------------------------------------------------- claim: open_judgments

def claim(path, by, limit=1, lease_s=LEASE_S, clock=None):
    """Lease up to `limit` open Decisions to agent `by` in one transaction. An agent's own live lease with no Judgment
    yet comes back first (a resumed agent picks up where it stopped). {claimed: [] when nothing is open for `by`,
    still_open: how many more are open to `by` after this claim}."""
    def tx(cur):
        now = now_iso(clock)  # read under the writer lock, so commit order and time order agree
        until = _plus(now, lease_s)
        held = _rows(cur, """MATCH (c:Claim {by: $by})-[:ON]->(d:Decision)
                             WHERE c.until > $now AND c.released_at IS NULL
                               AND NOT EXISTS { (d)<-[:ON]-(:Judgment {by: $by}) }
                             RETURN d.id AS decision_id, c.id AS claim_id, c.until AS until, c.commit AS commit
                             ORDER BY d.at, d.id""", {"by": by, "now": now})
        out = [{**h, "by": by, "resumed": True} for h in held[:limit]]
        if len(out) < limit:
            for r in _rows(cur, graph.statement("ledger_open"), {"by": by, "now": now, "limit": limit - len(out)}):
                c = _rows(cur, graph.statement("ledger_claim"), {
                    "decision_id": r["decision_id"], "claim_id": f"claim:{r['decision_id']}@{by}", "by": by,
                    "until": until, "now": now})[0]
                out.append({"decision_id": r["decision_id"], **c, "resumed": False, "judges_before": r["judges"]})
        still = _rows(cur, graph.statement("ledger_open"), {"by": by, "now": now, "limit": 1_000_000})
        return {"claimed": out, "still_open": len(still)}

    return transaction(path, tx)


# ---------------------------------------------------------------- record_judgment

def evidence_cypher(leg_id):
    """A statement anyone can paste into `relate --database <ledger>` to re-read the evidence a Judgment was given:
    the asked leg and the six legs before it on the aircraft with BTS's own minutes, and TailChain's Decision."""
    lit = leg_id.replace("\\", "").replace("'", "")
    return (f"MATCH (l:Leg {{id: '{lit}'}}) OPTIONAL MATCH (l)<-[:ABOUT]-(d:Decision) "
            f"OPTIONAL MATCH p = (l)<-[:NEXT_ON_TAIL*0..6]-(u:Leg) "
            f"RETURN d.id AS decision, d.verdict AS tailchain, length(p) AS hops, u.id AS leg, u.arr_delay AS arr_delay, "
            f"u.cancelled AS cancelled, u.cancel_code AS cancel_code, u.late_aircraft_min AS late_aircraft, "
            f"u.carrier_min AS carrier, u.weather_min AS weather, u.nas_min AS nas, u.security_min AS security "
            f"ORDER BY hops")


def validate(verdict, confidence, rationale, legs):
    if verdict not in VERDICTS:
        raise LedgerError(f"verdict must be one of {', '.join(VERDICTS)}, got {verdict!r}")
    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        raise LedgerError(f"confidence must be a number from 0 to 1, got {confidence!r}") from None
    if not 0 <= confidence <= 1:
        raise LedgerError(f"confidence must be from 0 to 1, got {confidence}")
    rationale = str(rationale or "").strip()
    if not rationale:
        raise LedgerError("rationale is required: say what in the evidence decided it")
    if len(rationale) > MAX_RATIONALE:
        raise LedgerError(f"rationale is {len(rationale)} characters; at most {MAX_RATIONALE}")
    out = []
    for x in legs or []:
        if not isinstance(x, dict) or not x.get("leg_id"):
            raise LedgerError(f"each leg is {{leg_id, role}}, got {x!r}")
        role = x.get("role") or "context"
        if role not in ROLES:
            raise LedgerError(f"leg role must be one of {', '.join(ROLES)}, got {role!r}")
        out.append({"leg_id": str(x["leg_id"]), "role": role})
    if sum(1 for x in out if x["role"] == "root") > 1:
        raise LedgerError("at most one leg has role root (where the delay started)")
    return confidence, rationale, out


def record(path, decision_id, by, model, verdict, confidence, rationale, legs=(), seq=None, clock=None):
    """Write agent `by`'s Judgment on `decision_id` as one transaction. Refused (LedgerError, nothing written) for an
    unknown Decision, a leg not in the ledger, a first Judgment without a live lease, or a seq that would change or skip
    a Judgment. A repeat of the agent's latest Judgment (same seq, or no seq and the same content) is returned
    unchanged with written False: the write is idempotent."""
    confidence, rationale, legs = validate(verdict, confidence, rationale, legs)
    claim_id = f"claim:{decision_id}@{by}"

    def tx(cur):
        now = now_iso(clock)  # read under the writer lock: the lease is checked at commit time
        d = _rows(cur, "MATCH (d:Decision {id: $id})-[:ABOUT]->(l:Leg) RETURN d.id AS id, l.id AS leg_id, "
                       "d.needs_judgment AS needs_judgment", {"id": decision_id})
        if not d:
            raise LedgerError(f"no Decision {decision_id} in this ledger; nothing was written (ids are why:<leg id>)")
        prior = _rows(cur, """MATCH (j:Judgment {by: $by})-[:ON]->(:Decision {id: $id})
                              RETURN j.id AS id, j.seq AS seq, j.verdict AS verdict, j.confidence AS confidence,
                                     j.rationale AS rationale, j.commit AS commit, j.at AS at ORDER BY j.seq DESC""",
                      {"by": by, "id": decision_id})
        same = lambda j: (j["verdict"], float(j["confidence"]), j["rationale"]) == (verdict, confidence, rationale)  # noqa: E731
        top = prior[0]["seq"] if prior else 0
        if seq is not None:
            hit = next((j for j in prior if j["seq"] == int(seq)), None)
            if hit:
                if not same(hit):
                    raise LedgerError(f"{hit['id']} exists with different content; Judgments are append-only: "
                                      f"record a revision with seq {top + 1} (or omit seq)")
                return {**hit, "written": False}
            if int(seq) != top + 1:
                raise LedgerError(f"seq {seq} would skip a revision: your next Judgment on {decision_id} is seq {top + 1}")
        elif prior and same(prior[0]):
            return {**prior[0], "written": False}
        n = top + 1
        if not prior:
            lease = _rows(cur, "MATCH (c:Claim {id: $id}) WHERE c.until > $now AND c.released_at IS NULL "
                               "RETURN c.until AS until", {"id": claim_id, "now": now})
            if not lease:
                raise LedgerError(f"no live lease by {by} on {decision_id}: call open_judgments to claim it (a lease "
                                  f"expires after {LEASE_S // 60} min; another agent may hold it); nothing was written")
        ids = sorted({x["leg_id"] for x in legs})
        found = {r["id"] for r in _rows(cur, "UNWIND $ids AS i MATCH (l:Leg {id: i}) RETURN l.id AS id", {"ids": ids})}
        if set(ids) - found:
            raise LedgerError(f"no leg {', '.join(sorted(set(ids) - found))} in this ledger; nothing was written")
        row = _rows(cur, graph.statement("ledger_record"), {
            "id": f"judgment:{decision_id}@{by}#{n}", "decision_id": decision_id, "by": by, "model": model,
            "verdict": verdict, "confidence": confidence, "rationale": rationale,
            "evidence_cypher": evidence_cypher(d[0]["leg_id"]), "now": now, "seq": n, "legs": legs,
            "prev_id": prior[0]["id"] if prior else None, "claim_id": claim_id})[0]
        return {"id": row["judgment_id"], "seq": row["seq"], "commit": row["commit"], "at": row["at"],
                "verdict": verdict, "confidence": confidence, "rationale": rationale, "written": True,
                "supersedes": prior[0]["id"] if prior else None}

    out = transaction(path, tx)
    return {"decision_id": decision_id, "by": by, **out}


# ---------------------------------------------------------------- reading the ledger

def open_read(path):
    """The ledger read-only (a directory store opens while an agent writes; a compacted .rl opens too)."""
    return graph.open_store(path)


def judgments(db, leg_id=None):
    return graph.run(db, "ledger_judgments", {"leg_id": leg_id})


def meta(db):
    r = graph.run_text(db, "MATCH (m:Meta {key: 'ledger'}) RETURN m.n AS commits, m.quorum AS quorum, "
                           "m.docket AS docket, m.source AS source, toString(m.created_at) AS created_at")
    if not r:
        raise LedgerError(f"{db.path} is not a ledger (no Meta {{key: 'ledger'}}): run `tailchain ledger init`")
    return r[0]
