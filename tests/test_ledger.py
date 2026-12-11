"""The Judgment Ledger (tailchain/ledger.py): init on a temporary clone, lease contention between two processes, MERGE
idempotency, append-only revisions, refusals, and the MCP gate. Stdlib unittest against bundles/demo.rl."""
import datetime as dt
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tailchain import graph, ledger  # noqa: E402

PY = ROOT / ".venv" / "bin" / "python"
DEMO = ROOT / "bundles" / "demo.rl"
DATE = "2026-09-21"
ENV = {"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin", "RELATE_TELEMETRY": "off"}

CLAIM = """
import sys, time
from tailchain import ledger
path, by, start = sys.argv[1], sys.argv[2], float(sys.argv[3])
while time.time() < start:
    time.sleep(0.001)
print(__import__("json").dumps(ledger.claim(path, by)))
"""


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def count(path, text, params=None):
    db = graph.open_store(path)
    try:
        return graph.run_text(db, text, params)[0]["n"]
    finally:
        db.close()


def later(minutes):
    return lambda: dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=minutes)


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="tailchain-ledger-")
        cls.demo_sha = sha(DEMO)
        cls.main = Path(cls.tmp.name) / "main"
        cls.one = Path(cls.tmp.name) / "one"
        cls.init_main = ledger.init(DEMO, cls.main, quorum=1, n=8, date=DATE)
        cls.init_one = ledger.init(DEMO, cls.one, quorum=1, n=1, date=DATE)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def claim_one(self, by):
        got = ledger.claim(self.main, by)["claimed"]
        self.assertEqual(len(got), 1, f"{by} claimed nothing")
        return got[0]["decision_id"]

    # ------------------------------------------------------------ init

    def test_init_clones_the_whole_public_graph(self):
        r = self.init_main
        self.assertEqual(r["decisions"], 22323)
        self.assertEqual(r["needs_judgment"], 5149)
        self.assertEqual(len(r["docket"]), 8)
        db = graph.open_store(DEMO)
        try:
            self.assertEqual(r["docket"], ledger.sample(db, 8, DATE))  # deterministic
        finally:
            db.close()
        self.assertTrue((self.main / "manifest.json").exists(), "a ledger is a directory store")
        self.assertEqual(sha(DEMO), self.demo_sha, "the public bundle must not change")

    def test_init_refuses_an_existing_ledger_and_public_stores(self):
        with self.assertRaises(SystemExit):
            ledger.init(DEMO, self.main)
        with self.assertRaises(SystemExit):
            ledger.init(DEMO, ROOT / "bundles" / "ledger-x")
        with self.assertRaises(SystemExit):
            ledger.check_ledger(Path(self.tmp.name) / "x.rl")

    # ------------------------------------------------------------ leases

    def test_lease_contention_between_two_processes(self):
        start = time.time() + 3
        procs = [subprocess.Popen([str(PY), "-c", CLAIM, str(self.one), by, str(start)], cwd=ROOT, env=ENV,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for by in ("p1", "p2")]
        outs = []
        for p in procs:
            out, err = p.communicate(timeout=120)
            self.assertEqual(p.returncode, 0, err)
            outs.append(json.loads(out))
        won = [o["claimed"] for o in outs if o["claimed"]]
        self.assertEqual(len(won), 1, f"exactly one process gets the one open Decision: {outs}")
        self.assertEqual(won[0][0]["decision_id"], self.init_one["docket"][0])
        self.assertEqual(sorted(o["still_open"] for o in outs), [0, 0])
        self.assertEqual(count(self.one, "MATCH (c:Claim) RETURN count(c) AS n"), 1)
        # an expired lease is reclaimable, and the first holder's Judgment is then refused
        winner = won[0][0]["by"]
        late = ledger.claim(self.one, "p3", clock=later(ledger.LEASE_S / 60 + 1))["claimed"]
        self.assertEqual([c["decision_id"] for c in late], self.init_one["docket"])
        with self.assertRaisesRegex(ledger.LedgerError, "no live lease"):
            ledger.record(self.one, late[0]["decision_id"], winner, "m", "untraceable", 0.5, "too late", [],
                          clock=later(ledger.LEASE_S / 60 + 1))

    def test_two_agents_claim_different_decisions(self):
        a, b = self.claim_one("lease-a"), self.claim_one("lease-b")
        self.assertNotEqual(a, b)
        self.assertEqual(ledger.claim(self.main, "lease-a")["claimed"][0]["decision_id"], a, "own lease resumes")

    # ------------------------------------------------------------ record

    def test_record_is_idempotent(self):
        d = self.claim_one("idem")
        leg = d.removeprefix("why:")
        args = (self.main, d, "idem", "m", "controllable", 0.8, "BTS codes it carrier", [{"leg_id": leg, "role": "root"}])
        first = ledger.record(*args)
        commits = count(self.main, "MATCH (m:Meta {key: 'ledger'}) RETURN m.n AS n")
        again = ledger.record(*args)
        with_seq = ledger.record(*args, seq=1)
        self.assertTrue(first["written"])
        self.assertFalse(again["written"])
        self.assertFalse(with_seq["written"])
        self.assertEqual(first["id"], f"judgment:{d}@idem#1")
        self.assertEqual(again["id"], first["id"])
        self.assertEqual(count(self.main, "MATCH (j:Judgment {by: 'idem'}) RETURN count(j) AS n"), 1)
        self.assertEqual(count(self.main, "MATCH (m:Meta {key: 'ledger'}) RETURN m.n AS n"), commits)
        self.assertEqual(count(self.main, "MATCH (:Judgment {by: 'idem'})-[r:CITES_LEG {role: 'root'}]->(:Leg) "
                                          "RETURN count(r) AS n"), 1)
        self.assertEqual(count(self.main, "MATCH (c:Claim {id: $id}) WHERE c.released_at IS NOT NULL "
                                          "RETURN count(c) AS n", {"id": f"claim:{d}@idem"}), 1, "lease released")

    def test_revision_supersedes_and_never_updates(self):
        d = self.claim_one("rev")
        one = ledger.record(self.main, d, "rev", "m", "controllable", 0.6, "first look", [])
        two = ledger.record(self.main, d, "rev", "m", "untraceable", 0.7, "second look", [])
        self.assertEqual((one["seq"], two["seq"]), (1, 2))
        self.assertEqual(two["supersedes"], one["id"])
        self.assertGreater(two["commit"], one["commit"])
        with self.assertRaisesRegex(ledger.LedgerError, "append-only"):
            ledger.record(self.main, d, "rev", "m", "not_controllable", 0.9, "rewrite history", [], seq=1)
        with self.assertRaisesRegex(ledger.LedgerError, "skip"):
            ledger.record(self.main, d, "rev", "m", "not_controllable", 0.9, "jump", [], seq=5)
        db = graph.open_store(self.main)
        try:
            rows = graph.run_text(db, "MATCH (j:Judgment {by: 'rev'}) OPTIONAL MATCH (j)-[:SUPERSEDES]->(p) "
                                      "RETURN j.seq AS seq, j.verdict AS verdict, j.rationale AS rationale, "
                                      "p.id AS supersedes ORDER BY seq")
        finally:
            db.close()
        self.assertEqual(rows, [{"seq": 1, "verdict": "controllable", "rationale": "first look", "supersedes": None},
                                {"seq": 2, "verdict": "untraceable", "rationale": "second look",
                                 "supersedes": one["id"]}])

    def test_refusals_write_nothing(self):
        before = (count(self.main, "MATCH (j:Judgment) RETURN count(j) AS n"),
                  count(self.main, "MATCH (m:Meta {key: 'ledger'}) RETURN m.n AS n"))
        with self.assertRaisesRegex(ledger.LedgerError, "no Decision why:2026-09-21:ZZ:1:AAA"):
            ledger.record(self.main, "why:2026-09-21:ZZ:1:AAA", "nobody", "m", "controllable", 0.5, "x", [])
        unclaimed = next(d for d in self.init_main["docket"]
                         if not count(self.main, "MATCH (c:Claim)-[:ON]->(:Decision {id: $id}) RETURN count(c) AS n",
                                      {"id": d}))
        with self.assertRaisesRegex(ledger.LedgerError, "no live lease"):
            ledger.record(self.main, unclaimed, "nobody", "m", "controllable", 0.5, "x", [])
        d = self.claim_one("legs")
        with self.assertRaisesRegex(ledger.LedgerError, "no leg 2026-09-21:ZZ:1:AAA"):
            ledger.record(self.main, d, "legs", "m", "controllable", 0.5, "x", [{"leg_id": "2026-09-21:ZZ:1:AAA"}])
        for bad in (("maybe", 0.5, "x"), ("controllable", 1.5, "x"), ("controllable", 0.5, " ")):
            with self.assertRaises(ledger.LedgerError):
                ledger.record(self.main, d, "legs", "m", *bad, [])
        self.assertEqual(before[0], count(self.main, "MATCH (j:Judgment) RETURN count(j) AS n"))
        self.assertEqual(before[1] + 1, count(self.main, "MATCH (m:Meta {key: 'ledger'}) RETURN m.n AS n"),
                         "only the claim committed")

    # ------------------------------------------------------------ MCP and CLI

    def test_mcp_lists_ledger_tools_only_with_ledger_and_fixes_identity(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "record_judgment", "arguments": {
                     "decision_id": self.init_main["docket"][0], "verdict": "controllable", "confidence": 0.5,
                     "rationale": "x", "by": "someone-else"}}}]
        stdin = "\n".join(json.dumps(m) for m in msgs) + "\n"

        def session(*extra, env=None):
            p = subprocess.run([str(PY), "-m", "tailchain.cli", "mcp", "--store", str(DEMO), *extra], cwd=ROOT,
                               env={**ENV, **(env or {})}, input=stdin, capture_output=True, text=True, timeout=120)
            return [json.loads(line) for line in p.stdout.splitlines()]

        plain = session()
        self.assertNotIn("open_judgments", [t["name"] for t in plain[1]["result"]["tools"]])
        self.assertIn("--ledger", plain[2]["error"]["message"])
        led = session("--ledger", str(self.main), env={"TAILCHAIN_LEDGER_BY": "agent-a"})
        names = [t["name"] for t in led[1]["result"]["tools"]]
        self.assertEqual(names[-3:], ["open_judgments", "record_judgment", "ledger_summary"])
        self.assertIn("why_late", names)
        self.assertTrue(led[2]["result"]["isError"])
        self.assertIn("writes as agent-a", led[2]["result"]["content"][0]["text"])

    def test_show_prints_judgments_in_seq_order(self):
        d = self.claim_one("show")
        ledger.record(self.main, d, "show", "m", "not_controllable", 0.55, "NAS on the asked leg", [])
        ledger.record(self.main, d, "show", "m", "controllable", 0.65, "carrier upstream", [])
        p = subprocess.run([str(PY), "-m", "tailchain.cli", "ledger", "show", d.removeprefix("why:"), "--ledger",
                            str(self.main)], cwd=ROOT, env=ENV, capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr)
        lines = p.stdout.splitlines()
        self.assertTrue(lines[0].startswith(f"{d}: TailChain decided "))
        mine = [line for line in lines if " show (m) " in line]
        self.assertEqual(len(mine), 2)
        self.assertIn("#1 show", mine[0])
        self.assertIn("[superseded]", mine[0])
        self.assertIn("#2 show", mine[1])
        self.assertIn("controllable, confidence 0.65", mine[1])


if __name__ == "__main__":
    unittest.main()
