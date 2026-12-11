"""python -m tailchain.cli, as a subprocess, against bundles/demo.rl (replicate/_raw/15-acceptance.md section 5)."""
import subprocess
import sys
import unittest

from tailchain import graph

STORE = ["--store", "bundles/demo.rl"]


def cli(*args):
    p = subprocess.run([sys.executable, "-m", "tailchain.cli", *args], cwd=graph.ROOT, capture_output=True,
                       text=True, timeout=120)
    return p.returncode, p.stdout, p.stderr


class Cli(unittest.TestCase):
    def test_hero_oh5376(self):
        rc, out, err = cli("why", "OH5376", "--date", "2026-09-21", *STORE)
        self.assertEqual(rc, 0, err)
        self.assertEqual(out, """\
decision: not_controllable (confidence high)
summary: OH5376 DCA→GRR arrived +140 min late; it started 3 flights back (8 h 51 min earlier, scheduled) on OH5626 RDU→DCA: an air-traffic (NAS) delay of 202 min, so it was not the airline's own delay (BTS: NAS).
root: 2026-09-21:OH:5626:RDU (NAS 202 min, 3 hops back)
  OH5376 DCA→GRR 2026-09-21 +140 min (BTS agrees)
  ← N613NN OH5501 ALB→DCA 2026-09-21 +168 late, 12 absorbed by turn, +156 passed on (BTS agrees)
  ← N613NN OH5501 DCA→ALB 2026-09-21 +193 late, +193 passed on (BTS agrees)
  ← N613NN OH5626 RDU→DCA 2026-09-21 +202 late, 16 absorbed by turn, +186 passed on (BTS agrees) [root: NAS delay at RDU]
verify: .venv/bin/python -m tailchain.cli why 2026-09-21:OH:5376:DCA --json
""")

    def test_dl1018_block(self):
        rc, out, err = cli("why", "DL1018", "--date", "2026-09-20", *STORE)
        self.assertEqual(rc, 0, err)
        self.assertEqual(out, """\
decision: controllable (confidence high)
summary: DL1018 FLL→RDU arrived +377 min late; it started 2 flights back (7 h 53 min earlier, scheduled) on DL1279 TPA→RDU: a carrier (airline) delay of 392 min, so it was the airline's own delay.
root: 2026-09-20:DL:1279:TPA (carrier 392 min, 2 hops back)
  DL1018 FLL→RDU 2026-09-20 +377 min (BTS agrees)
  ← N314NB DL1038 RDU→FLL 2026-09-20 +400 late, +400 passed on (BTS agrees)
  ← N314NB DL1279 TPA→RDU 2026-09-20 +409 late, +409 passed on (BTS agrees) [root: carrier delay at TPA]
verify: .venv/bin/python -m tailchain.cli why 2026-09-20:DL:1018:FLL --json
""")

    def test_bare_number_lists_candidates_and_exits_2(self):
        rc, out, _ = cli("why", "1018", "--date", "2026-09-20", *STORE)
        self.assertEqual(rc, 2)
        self.assertEqual(out, """\
1018 has no carrier code; pass one of these flights or leg ids:
  1018 on 2026-09-20: AA1018 PHX→DFW (2026-09-20:AA:1018:PHX), B61018 JFK→BOS (2026-09-20:B6:1018:JFK), AS1018 HNL→KOA (2026-09-20:AS:1018:HNL), DL1018 FLL→RDU (2026-09-20:DL:1018:FLL)
""")

    def test_flight_without_date_exits_1(self):
        rc, out, err = cli("why", "AA1234", *STORE)
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertEqual(err, "why: AA1234 is a flight number; add --date YYYY-MM-DD (its scheduled local departure "
                              "date), e.g. why AA1234 --date 2026-09-20, or pass a leg id\n")

    def test_date_outside_the_store_exits_2(self):
        rc, out, err = cli("why", "DL1018", "--date", "2026-10-05", *STORE)
        self.assertEqual(rc, 2)
        self.assertEqual(out, "")
        self.assertEqual(err, "error: store bundles/demo.rl covers 2026-09-19..2026-09-23; no data for 2026-10-05 "
                              "(leg dates are scheduled local departure dates)\n")


if __name__ == "__main__":
    unittest.main()
