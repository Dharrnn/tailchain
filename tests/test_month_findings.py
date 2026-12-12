"""The README headline findings recomputed by tailchain/month_findings.py on bundles/demo.rl (read-only)."""
import unittest
from pathlib import Path

from tailchain import month_findings

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "bundles" / "demo.rl"


class MonthFindingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mtime = DEMO.stat().st_mtime_ns
        cls.r = month_findings.findings(DEMO)

    def test_late_aircraft_population(self):
        self.assertEqual(self.r["late_aircraft"], {"flights": 9068, "minutes": 654733})

    def test_minutes_by_verdict(self):
        b = self.r["by_verdict"]
        self.assertEqual([b[v]["minutes"] for v in month_findings.VERDICTS], [156793, 236866, 261074])
        self.assertEqual([round(b[v]["share"] * 100, 1) for v in month_findings.VERDICTS], [23.9, 36.2, 39.9])
        self.assertEqual(self.r["undecided"], {"flights": 0, "minutes": 0})

    def test_three_hour_controllable(self):
        self.assertEqual(self.r["three_hour_controllable"], 182)

    def test_totals_and_counts(self):
        self.assertEqual((self.r["store"], self.r["legs"]), ("demo.rl", 75448))
        self.assertTrue(self.r["complete"])
        self.assertEqual(self.r["decisions"], self.r["decidable"])
        tot = month_findings.total([self.r, self.r])
        self.assertEqual(tot["late_aircraft"]["minutes"], 2 * 654733)
        self.assertEqual(tot["three_hour_controllable"], 364)
        self.assertEqual(round(tot["by_verdict"]["controllable"]["share"], 4), 0.2395)

    def test_store_untouched(self):
        self.assertEqual(DEMO.stat().st_mtime_ns, self.mtime)


if __name__ == "__main__":
    unittest.main()
