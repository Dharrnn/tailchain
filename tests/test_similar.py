"""Delay fingerprints and Relate VECTOR search (tailchain/similar.py, queries/similar_delays.cypher)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tailchain import graph, similar

ROOT = Path(__file__).resolve().parent.parent


def leg(db, flight, date):
    return graph.resolve_leg(db, flight, date)


class FingerprintTests(unittest.TestCase):
    def test_dimensions_are_fixed_and_scaled(self):
        row = {"arr_delay": 140, "cancelled": False, "sched_dep_utc": "2026-09-21T06:00:00", "verdict": "not_controllable",
               "hops": 3, "carrier_min": 0, "nas_min": 100, "weather_min": 100, "security_min": 0, "cites": 1,
               "root_dep": "2026-09-21T03:00:00", "prev_arr": "2026-09-21T02:00:00"}
        fp = similar.fingerprint(row)
        self.assertEqual(len(fp), len(similar.DIMS))
        self.assertTrue(all(0 <= x <= 1 for x in fp))
        self.assertEqual(fp, similar.fingerprint(row))
        self.assertEqual(dict(zip(similar.DIMS, fp))["share_nas"], 0.5)
        self.assertEqual(dict(zip(similar.DIMS, fp))["hops"], 0.5)
        self.assertEqual(dict(zip(similar.DIMS, fp))["program_in_force"], 1.0)

    def test_cancelled_leg_without_root(self):
        fp = dict(zip(similar.DIMS, similar.fingerprint(
            {"arr_delay": None, "cancelled": True, "sched_dep_utc": None, "verdict": "untraceable", "hops": None,
             "carrier_min": None, "nas_min": None, "weather_min": None, "security_min": None, "cites": 0,
             "root_dep": None, "prev_arr": None})))
        self.assertEqual((fp["log_delay"], fp["cancelled"], fp["untraceable"], fp["root_slack"]), (0.0, 1.0, 1.0, 0.5))


class SimilarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.store = Path(cls.tmp) / "demo.rl"
        shutil.copy(ROOT / "bundles" / "demo.rl", cls.store)
        cls.n = similar.add_fingerprints(cls.store, log=lambda *_: None)
        cls.db = graph.open_store(cls.store)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_every_decision_fingerprinted(self):
        self.assertGreater(self.n, 20000)

    def test_oh5376_neighbours_are_nas_not_controllable(self):
        rows = similar.similar(self.db, leg(self.db, "OH5376", "2026-09-21"), 10)
        self.assertEqual(len(rows), 10)
        self.assertGreaterEqual(sum(r["verdict"] == "not_controllable" and r["cause"] == "NAS" for r in rows), 8)

    def test_dl1018_neighbours_are_controllable_carrier(self):
        rows = similar.similar(self.db, leg(self.db, "DL1018", "2026-09-20"), 10)
        self.assertGreaterEqual(sum(r["verdict"] == "controllable" and r["cause"] == "carrier" for r in rows), 8)

    def test_text_and_self_excluded(self):
        lid = leg(self.db, "OH5376", "2026-09-21")
        rows = similar.similar(self.db, lid, 5)
        self.assertNotIn(lid, [r["leg_id"] for r in rows])
        self.assertTrue(similar.similar_text(lid, rows).startswith("Delays like OH5376 DCA→GRR 2026-09-21 (+140"))

    def test_not_late_leg_has_no_neighbours(self):
        self.assertEqual(similar.similar(self.db, "2026-09-21:ZZ:1:AAA", 5), [])

    def test_cli_and_mcp(self):
        out = subprocess.run([str(ROOT / "tailchain.sh"), "similar", "OH5376", "--date", "2026-09-21", "--store",
                              str(self.store)], cwd=ROOT, text=True, capture_output=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("Delays like OH5376 DCA→GRR", out.stdout)
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                    "name": "similar_delays", "arguments": {"leg_id": "2026-09-21:OH:5376:DCA", "k": 3}}}]
        p = subprocess.run([str(ROOT / "tailchain.sh"), "mcp", "--store", str(self.store)], cwd=ROOT, text=True,
                           input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, timeout=120)
        got = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertIn("similar_delays", [t["name"] for t in got[1]["result"]["tools"]])
        self.assertFalse(got[2]["result"].get("isError"), got[2])


if __name__ == "__main__":
    unittest.main()
