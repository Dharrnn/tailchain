"""Counts the spec pins on bundles/demo.rl (04 section 3, 03 section 2, 15 section 3). Read-only."""
import hashlib
import unittest

from tailchain import graph

MIN_TURN_SHA256 = "b73f2e1e22a1f4f63234f2443e44063509b49d556a97d57c0c242cda51fef80a"

NODES = {"Leg": 75448, "Airport": 349, "Aircraft": 5224, "Carrier": 12, "Bank": 4304, "Decision": 22323}
RELS = {"NEXT_ON_TAIL": 67072, "FLOWN_BY": 75093, "MARKETED_BY": 75448, "DEPARTS_IN": 42105,
        "ARRIVES_IN": 40066, "AT_HUB": 4304, "BANK_OF": 4304, "ROOTED_AT": 20300, "VIA": 5172}
VERDICTS = {"controllable": 8341, "not_controllable": 11179, "untraceable": 2803}


class DemoBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = graph.open_store("bundles/demo.rl")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def count(self, text):
        return graph.run_text(self.db, text)[0]["n"]

    def test_node_counts(self):
        for label, n in NODES.items():
            with self.subTest(label=label):
                self.assertEqual(self.count(f"MATCH (x:{label}) RETURN count(x) AS n"), n)

    def test_relationship_counts(self):
        for rel, n in RELS.items():
            with self.subTest(rel=rel):
                self.assertEqual(self.count(f"MATCH ()-[r:{rel}]->() RETURN count(r) AS n"), n)

    def test_decision_verdicts(self):
        rows = graph.run_text(self.db, "MATCH (d:Decision) RETURN d.verdict AS v, count(d) AS n")
        self.assertEqual({r["v"]: r["n"] for r in rows}, VERDICTS)

    def test_own_root_decisions_agree_with_the_qpp(self):
        rows = graph.run_text(self.db, "MATCH (d:Decision) WHERE d.hops = 0 RETURN d.qpp_agrees AS a, count(d) AS n")
        self.assertEqual({r["a"]: r["n"] for r in rows}, {True: 11601})

    def test_min_turn_table_is_frozen(self):
        data = (graph.ROOT / "web" / "data" / "min_turn.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), MIN_TURN_SHA256)


if __name__ == "__main__":
    unittest.main()
