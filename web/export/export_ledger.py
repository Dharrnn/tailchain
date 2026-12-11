"""Export the Judgment Ledger (bundles/ledger-demo.rl) to web/data/ledger.json.gz for the page.

Reads the committed ledger read-only through the Python binding: its 24 Judgments, their ON, CITES_LEG and
SUPERSEDES relationships, and the ledger's Meta node (tailchain/ledger.py has the schema), plus the headline numbers
of results/ledger_summary.json. Deterministic: rows sorted, JSON with sorted keys, gzip with mtime 0 and no file name,
so a re-run on the same ledger writes the same bytes.

The page's loaders MATCH the Decision and Leg nodes by id and CREATE the edges, so a missing node would drop an edge
silently: every judged Decision and every cited Leg is checked against web/data/demo.json.gz first, and so is
TailChain's verdict on each judged Decision.

    .venv/bin/python web/export/export_ledger.py
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "bundles" / "ledger-demo.rl"
SUMMARY = ROOT / "results" / "ledger_summary.json"
DEMO = ROOT / "web" / "data" / "demo.json.gz"
OUT = ROOT / "web" / "data" / "ledger.json.gz"

JUDGMENTS = """MATCH (j:Judgment)-[:ON]->(d:Decision)
RETURN j.id AS id, j.by AS by, j.model AS model, j.verdict AS verdict, j.confidence AS confidence,
       j.rationale AS rationale, j.evidence_cypher AS evidence_cypher, j.at AS at, j.seq AS seq, j.commit AS commit,
       d.id AS decision_id, d.verdict AS tailchain_verdict
ORDER BY id"""
CITES = """MATCH (j:Judgment)-[r:CITES_LEG]->(l:Leg)
RETURN j.id AS judgment_id, l.id AS leg_id, r.role AS role ORDER BY judgment_id, leg_id, role"""
SUPERSEDES = """MATCH (j:Judgment)-[:SUPERSEDES]->(p:Judgment)
RETURN j.id AS judgment_id, p.id AS previous_id ORDER BY judgment_id, previous_id"""
META = """MATCH (m:Meta {key: 'ledger'})
RETURN m.n AS n, m.quorum AS quorum, m.docket AS docket, m.source AS source, m.created_at AS created_at"""


def rows(cur, text):
    cur.execute(text)
    return [dict(r) for r in cur.fetchall()]


def headline(s):
    """The numbers the page and the tests quote from results/ledger_summary.json."""
    return {
        "commits": s["commits"],
        "quorum": s["quorum"],
        "docket": s["docket"],
        "judgments": s["judgments"]["total"],
        "decisions_judged": s["judgments"]["decisions_judged"],
        "unanimous": s["between_agents"]["unanimous"],
        "decisions_with_2_or_more": s["between_agents"]["decisions_with_2_or_more"],
        "agree_with_tailchain": s["with_tailchain"]["agree"],
        "verdicts": dict(sorted(s["verdicts"].items())),
        "agents": sorted(s["agents"]),
        "model": s["runs"]["model"],
        "cost_usd": s["runs"]["total_cost_usd"],
        "how": s["runs"]["how"],
    }


def check(judgments, cites, demo):
    """Every judged Decision and cited Leg must be in the page's graph, with the same TailChain verdict."""
    legs = {r[0] for r in demo["legs"]["rows"]}
    verdict = {f"why:{r[0]}": r[1] for r in demo["decisions"]}
    problems = []
    for j in judgments:
        if j["decision_id"] not in verdict:
            problems.append(f"{j['id']}: Decision {j['decision_id']} is not in demo.json.gz")
        elif verdict[j["decision_id"]] != j["tailchain_verdict"]:
            problems.append(f"{j['id']}: TailChain's verdict is {j['tailchain_verdict']} in the ledger, "
                            f"{verdict[j['decision_id']]} in demo.json.gz")
    problems += [f"{c['judgment_id']}: cited leg {c['leg_id']} is not in demo.json.gz" for c in cites if c["leg_id"] not in legs]
    if problems:
        sys.exit("export_ledger: the ledger does not fit the page's graph:\n  " + "\n  ".join(problems))


def main():
    conn = relate.connect(str(LEDGER), read_only=True)
    try:
        cur = conn.cursor()
        judgments = rows(cur, JUDGMENTS)
        cites = rows(cur, CITES)
        supersedes = rows(cur, SUPERSEDES)
        meta = rows(cur, META)
    finally:
        conn.close()
    if len(meta) != 1:
        sys.exit(f"export_ledger: expected one Meta {{key: 'ledger'}}, found {len(meta)}")
    demo = json.loads(gzip.decompress(DEMO.read_bytes()))
    check(judgments, cites, demo)
    summary = headline(json.loads(SUMMARY.read_text()))
    if summary["judgments"] != len(judgments) or summary["commits"] != meta[0]["n"]:
        sys.exit(f"export_ledger: results/ledger_summary.json ({summary['judgments']} judgments, {summary['commits']} "
                 f"commits) does not match the ledger ({len(judgments)}, {meta[0]['n']})")
    body = {
        "judgments": judgments,
        "cites": [[c["judgment_id"], c["leg_id"], c["role"]] for c in cites],
        "supersedes": [[s["judgment_id"], s["previous_id"]] for s in supersedes],
        "ledger": {**meta[0], "docket": sorted(meta[0]["docket"] or [])},
        "summary": summary,
    }
    version = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    out = {"format": 1, "source": str(LEDGER.relative_to(ROOT)), "demo_version": demo["meta"]["version"],
           "version": version, **body}
    data = json.dumps(out, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    OUT.write_bytes(gzip.compress(data, compresslevel=9, mtime=0))
    print(f"{OUT.relative_to(ROOT)}: {len(judgments)} judgments, {len(cites)} CITES_LEG, {len(supersedes)} SUPERSEDES, "
          f"{OUT.stat().st_size} bytes, version {version[:12]}")


if __name__ == "__main__":
    main()
