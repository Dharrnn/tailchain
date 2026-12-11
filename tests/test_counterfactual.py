"""What if the root had left on time (tailchain/counterfactual.py): Relate transaction vs the pure-Python reference,
rollback leaves the store untouched, CLI and MCP. Stdlib unittest against bundles/demo.rl (read-only)."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tailchain import cli, counterfactual as cf, graph, mcp  # noqa: E402

DEMO = ROOT / "bundles" / "demo.rl"
HERO = "2026-09-21:OH:5376:DCA"
DL = "2026-09-20:DL:1018:FLL"


class Carry(unittest.TestCase):
    def test_carry_and_shift(self):
        self.assertEqual(cf.carry(100, 60, 50), 90)        # 10 min of slack absorbed
        self.assertEqual(cf.carry(100, 20, 50), 100)       # turn already tight: nothing absorbed
        self.assertEqual(cf.carry(None, 90, 50), 0)
        self.assertEqual(cf.carry(-5, 90, 50), 0)
        self.assertEqual(cf.shift(100, -40), 60)
        self.assertEqual(cf.shift(30, -100), 0)            # floored at on time
        self.assertEqual(cf.shift(-8, -100), -8)           # an early arrival stays as observed
        self.assertIsNone(cf.shift(None, -5))


class WhatIf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = graph.open_store(DEMO)
        cls.hero = cf.what_if(cls.db, HERO)
        cls.dl = cf.what_if(cls.db, DL)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_hero_answer(self):
        r = self.hero
        self.assertTrue(r["simulated"])
        self.assertEqual((r["root"], r["tail"], r["own_cause_min"]), ("2026-09-21:OH:5626:RDU", "N613NN", 202))
        self.assertTrue(r["text"].startswith("If OH5626 RDU→DCA had left on time, N613NN's next "))
        self.assertTrue(r["text"].endswith("simulated in a Relate transaction and rolled back."))
        t = r["tally"]
        self.assertEqual(t["delay_min_saved"], t["delay_min_before"] - t["delay_min_after"])
        self.assertGreater(t["delay_min_saved"], 0)
        self.assertLessEqual(t["legs_late_after"], t["legs_late_before"])
        self.assertEqual(t["flipped_to_on_time"], sum(1 for l in r["legs"] if (l["arr_before"] or 0) >= 15
                                                       and not (l["arr_after"] or 0) >= 15))

    def test_root_loses_its_own_minutes_and_nothing_gets_worse(self):
        for r in (self.hero, self.dl):
            root = r["legs"][0]
            self.assertEqual(root["arr_after"], cf.shift(root["arr_before"], -r["own_cause_min"]))
            for l in r["legs"]:
                if l["arr_before"] is not None:
                    self.assertLessEqual(l["arr_after"], l["arr_before"])
                    self.assertGreaterEqual(l["arr_after"], min(l["arr_before"], 0))

    def test_relate_agrees_with_reference_exactly(self):
        for leg in (HERO, DL, "2026-09-21:OH:5501:DCA"):
            root = cli.why_answer(self.db, leg)["root"]
            legs = cf.rotation(self.db, root["leg_id"])
            own = root["minutes"] or 0
            self.assertEqual(cf.in_relate(legs, own)["after"], cf.reference(legs, own), leg)

    def test_rollback_leaves_store_unchanged(self):
        r = self.hero
        self.assertTrue(r["rolled_back"] and r["store_unchanged"])
        legs = cf.rotation(self.db, r["root"])
        run = cf.in_relate(legs, r["own_cause_min"])
        self.assertEqual(run["store_before"], run["store_after"])
        self.assertEqual(run["store_before"]["legs"], len(legs))
        self.assertLessEqual(run["steps"], cf.MAX_STEPS)

    def test_public_store_is_never_written(self):
        before = hashlib.sha256(DEMO.read_bytes()).hexdigest()
        db = graph.open_store(DEMO)
        try:
            cf.what_if(db, HERO)
        finally:
            db.close()
        self.assertEqual(hashlib.sha256(DEMO.read_bytes()).hexdigest(), before)

    def test_no_root_is_a_note(self):
        r = cf.what_if(self.db, "2026-09-21:AA:1008:DFW")
        self.assertFalse(r["simulated"])
        self.assertIn("no upstream root", r["note"])

    def test_unknown_leg(self):
        r = cf.what_if(self.db, "2026-09-21:ZZ:1:AAA")
        self.assertFalse(r["found"])


class Surfaces(unittest.TestCase):
    def test_mcp_tool_is_read_only_and_answers(self):
        tool = next(t for t in mcp.TOOLS if t["name"] == "what_if_on_time")
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        out = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "what_if_on_time", "arguments": {"flight": "OH5376", "date": "2026-09-21"}}}, graph.open_store(DEMO))
        self.assertFalse(out["result"]["isError"])
        body = json.loads(out["result"]["content"][0]["text"])
        self.assertTrue(body["simulated"] and body["store_unchanged"])

    def test_cli(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["whatif", "OH5376", "--date", "2026-09-21", "--store", str(DEMO)])
        self.assertEqual(rc, 0)
        self.assertIn("If OH5626 RDU→DCA had left on time", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
