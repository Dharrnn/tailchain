"""DOT dashboard commitments attached only to controllable answers (tailchain/commitments.py)."""
import unittest
from pathlib import Path

from tailchain import cli, commitments, graph

ROOT = Path(__file__).resolve().parent.parent


class CommitmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = graph.open_store(ROOT / "bundles" / "demo.rl")

    def test_controllable_delta_lists_meal_commitment(self):
        ans = cli.why_answer(self.db, "2026-09-20:DL:1018:FLL")
        dot = commitments.for_answer(self.db, ans)
        self.assertEqual((dot["sold_by"], dot["airline"], dot["wait_min"]), ("DL", "Delta", 385))
        self.assertTrue(dot["wait_3h_or_more"])
        self.assertIn("Meal or meal cash/voucher when the delay results in a wait of 3 hours or more", dot["commits"])
        self.assertIn("Cash compensation when the delay results in a wait of 3 hours or more from the scheduled "
                      "departure time", dot["does_not_commit"])

    def test_not_controllable_gets_nothing(self):
        ans = cli.why_answer(self.db, "2026-09-21:OH:5376:DCA")
        self.assertIsNone(commitments.for_answer(self.db, ans))

    def test_table_is_dot_as_read(self):
        t = commitments.table()
        self.assertEqual(t["page_last_updated"], "2024-12-10")
        self.assertFalse(any(c["cash_3h"] for c in t["carriers"].values()))
        self.assertFalse(t["carriers"]["F9"]["hotel_overnight"])


if __name__ == "__main__":
    unittest.main()
