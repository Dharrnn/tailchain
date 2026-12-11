"""The carry-rule backtest (tailchain/backtest.py): the headline numbers recomputed from the store by a second,
independent route (NEXT_ON_TAIL.gap_min, no shared code), and results/backtest.json matches the store."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tailchain import backtest, graph  # noqa: E402

DEMO = ROOT / "bundles" / "demo.rl"
SQL = """MATCH (u:Leg)-[r:NEXT_ON_TAIL]->(l:Leg)
WHERE NOT l.cancelled AND l.dep_delay IS NOT NULL
RETURN l.carrier AS c, l.origin AS o, r.gap_min AS gap, u.arr_delay AS inb, u.cancelled AS ucan, l.dep_delay AS dep"""


def prf(tp, fp, fn):
    p, r = tp / (tp + fp), tp / (tp + fn)
    return round(p, 4), round(r, 4), round(2 * p * r / (p + r), 4)


class Backtest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = graph.open_store(DEMO)
        cls.res = backtest.backtest(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_predict(self):
        self.assertEqual(backtest.predict(100, 60, 50), 90)
        self.assertEqual(backtest.predict(20, 120, 50), 0)     # slack swallows it
        self.assertEqual(backtest.predict(None, 10, 50), 0)

    def test_headline_recomputed_from_the_store(self):
        t = graph.min_turn_table()
        n = tp = fp = fn = ntp = nfp = nfn = pos = 0
        for r in graph.run_text(self.db, SQL):
            inb = None if r["ucan"] else r["inb"]
            mt = graph.min_turn_for(t, r["c"], r["o"])
            pred = max(0, (inb or 0)) - max(0, r["gap"] - mt) >= 15
            naive, act = (inb or 0) >= 15, r["dep"] >= 15
            n += 1
            pos += act
            tp += pred and act
            fp += pred and not act
            fn += (not pred) and act
            ntp += naive and act
            nfp += naive and not act
            nfn += (not naive) and act
        o = self.res["overall"]
        self.assertEqual(o["legs"], n)
        self.assertEqual(o["base_rate"], round(pos / n, 4))
        c, b = o["carry_rule"], o["naive_inbound_late"]
        self.assertEqual((c["tp"], c["fp"], c["fn"]), (tp, fp, fn))
        self.assertEqual((c["precision"], c["recall"], c["f1"]), prf(tp, fp, fn))
        self.assertEqual((b["tp"], b["fp"], b["fn"]), (ntp, nfp, nfn))
        self.assertEqual((b["precision"], b["recall"], b["f1"]), prf(ntp, nfp, nfn))

    def test_per_day_adds_up(self):
        days = self.res["per_day"].values()
        self.assertEqual(sum(d["legs"] for d in days), self.res["overall"]["legs"])
        for k in ("tp", "fp", "fn", "tn"):
            self.assertEqual(sum(d["carry_rule"][k] for d in days), self.res["overall"]["carry_rule"][k])

    def test_carry_rule_beats_baseline_on_precision(self):
        o = self.res["overall"]
        self.assertGreater(o["carry_rule"]["precision"], o["naive_inbound_late"]["precision"])

    def test_committed_results_match_the_store(self):
        self.assertEqual(json.loads((ROOT / "results" / "backtest.json").read_text()), self.res)


if __name__ == "__main__":
    unittest.main()
