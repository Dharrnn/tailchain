"""Decision nodes: TailChain's own verdict for every late or cancelled leg (replicate/04-build-pipeline.md §4)."""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
import time

from tailchain import graph, mcp

METHOD = ("why_late: slack-aware root (graph.attribute, why v2, PREREG A2.8), the root cross-checked by bts-codes-v1 "
          "and by the Cypher 25 quantified path pattern")
QUERY_FILES = ("queries/why_late.cypher", "queries/why_root_qpp.cypher")
QUERIES = " ".join(QUERY_FILES)
BATCH = 5000

NODE = """UNWIND $rows AS r MATCH (l:Leg {id: r.leg})
CREATE (d:Decision {id: 'why:' + r.leg, verdict: r.verdict, cause: r.cause, root_cause_min: r.root_cause_min,
                    hops: r.hops, span_min: r.span_min, confidence: r.confidence, needs_judgment: r.needs_judgment,
                    rules_agree: r.rules_agree, qpp_agrees: r.qpp_agrees, end: r.end, at: l.sched_dep_utc,
                    method: $method, queries: $queries, query_hash: $query_hash, computed_at: date($computed_at),
                    derived: true})
CREATE (d)-[:ABOUT]->(l)"""
ROOTED = "UNWIND $rows AS r MATCH (d:Decision {id: 'why:' + r[0]}), (l:Leg {id: r[1]}) CREATE (d)-[:ROOTED_AT]->(l)"
VIA = "UNWIND $rows AS r MATCH (d:Decision {id: 'why:' + r[0]}), (l:Leg {id: r[1]}) CREATE (d)-[:VIA {hops: r[2]}]->(l)"
CITES = """UNWIND $rows AS r MATCH (d:Decision {id: 'why:' + r[0]}), (x:Advisory {id: r[1]})
CREATE (d)-[:CITES {overlap_min: r[2]}]->(x)"""
WAITS = """UNWIND $roots AS rid MATCH (l:Leg {id: rid})-[w:WAITED_DURING]->(x:Advisory)
RETURN l.id AS leg, x.id AS advisory, w.overlap_min AS overlap_min ORDER BY leg, advisory"""


def query_hash():
    return hashlib.sha256(b"".join((graph.ROOT / f).read_bytes() for f in QUERY_FILES)).hexdigest()


def compute(db, log=print):
    legs = [r["leg_id"] for r in graph.run(db, "decision_population")]
    nodes, rooted, via, roots_of = [], [], [], {}
    t0 = time.time()
    for n, leg in enumerate(legs, 1):
        res = graph.why(db, leg)
        ch = mcp.decision_chain(res)
        if ch["decision"] not in ("controllable", "not_controllable", "untraceable"):
            raise ValueError(f"{leg}: population leg answered {ch['decision']}")
        root = ch["root"]
        qpp = graph.qpp_agrees(res, graph.qpp_root(db, leg))
        nodes.append({"leg": leg, "verdict": ch["decision"], "cause": root and root["cause"],
                      "root_cause_min": root and root["minutes"], "hops": root and root["hops_back"],
                      "span_min": root and root["span_min"], "confidence": ch["confidence"],
                      "needs_judgment": ch["needs_judgment"], "rules_agree": ch["rules"]["agree"],
                      "qpp_agrees": qpp, "end": ch["end"]})
        if root:
            rooted.append([leg, root["leg_id"]])
            roots_of[leg] = root["leg_id"]
        for i, h in enumerate(ch["chain"]):
            if h["role"] == "inherited":
                hops = next(p["hops"] for p in res["path"] if p["leg_id"] == h["leg_id"])
                via.append([leg, h["leg_id"], hops])
        if n % 5000 == 0:
            log(f"  {n}/{len(legs)} decided ({time.time() - t0:.0f}s)")
    cites = []
    has_adv = graph.run_text(db, "MATCH (x:Advisory) RETURN count(x) AS n")[0]["n"] > 0
    if has_adv and roots_of:
        roots = sorted(set(roots_of.values()))
        waits = {}
        for i in range(0, len(roots), BATCH):
            for w in graph.run_text(db, WAITS, {"roots": roots[i:i + BATCH]}):
                waits.setdefault(w["leg"], []).append(w)
        for leg, rid in sorted(roots_of.items()):
            for w in waits.get(rid, []):
                cites.append([leg, w["advisory"], w["overlap_min"]])
    return nodes, rooted, via, cites


def run(store, computed_at=None, log=print):
    computed_at = computed_at or dt.datetime.now(dt.timezone.utc).date().isoformat()
    db = graph.open_store(store, read_only=False)
    nodes, rooted, via, cites = compute(db, log)
    shared = {"method": METHOD, "queries": QUERIES, "query_hash": query_hash(), "computed_at": computed_at}
    conn = db.conn
    cur = conn.cursor()
    try:
        cur.execute("MATCH (d:Decision) DETACH DELETE d")
        cur.execute("CREATE INDEX decision_id IF NOT EXISTS FOR (d:Decision) ON (d.id)")
        for i in range(0, len(nodes), BATCH):
            cur.execute(NODE, {"rows": nodes[i:i + BATCH], **shared})
        for q, rows in ((ROOTED, rooted), (VIA, via), (CITES, cites)):
            for i in range(0, len(rows), BATCH):
                cur.execute(q, {"rows": rows[i:i + BATCH]})
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    by = {v: sum(1 for x in nodes if x["verdict"] == v) for v in ("controllable", "not_controllable", "untraceable")}
    line = (f"{db.path}: {len(nodes)} Decisions ({by['controllable']} controllable, {by['not_controllable']} "
            f"not_controllable, {by['untraceable']} untraceable), {len(rooted)} ROOTED_AT, {len(via)} VIA, "
            f"{len(cites)} CITES; computed_at {computed_at}")
    db.close()
    return line


if __name__ == "__main__":
    print(run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
