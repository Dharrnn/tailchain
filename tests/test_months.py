"""tailchain/months.py: the month -> dates helper (no month stores needed)."""
import unittest

from tailchain import months


class MonthDates(unittest.TestCase):
    def test_every_day_in_order(self):
        d = months.month_dates("2026-09")
        self.assertEqual(len(d), 30)
        self.assertEqual((d[0], d[-1]), ("2026-09-01", "2026-09-30"))
        self.assertEqual(list(d), sorted(d))

    def test_month_lengths(self):
        self.assertEqual(len(months.month_dates("2026-02")), 28)
        self.assertEqual(len(months.month_dates("2026-01")), 31)


if __name__ == "__main__":
    unittest.main()
