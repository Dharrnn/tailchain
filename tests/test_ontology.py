"""ontology/tailchain.yaml and `tailchain ontology apply` (replicate/_raw/03-graph-model.md section 7 and 9)."""
import hashlib
import re
import tempfile
import unittest
from pathlib import Path

import relate

from tailchain import ontology

ROOT = Path(__file__).resolve().parent.parent
YAML = (ROOT / "ontology" / "tailchain.yaml").read_text(encoding="utf-8")
DEMO = ROOT / "bundles" / "demo.rl"
SPEC_COUNTS = {"NODE_PROPERTY_TYPE": 105, "NODE_PROPERTY_EXISTENCE": 39, "RELATIONSHIP_SOURCE_LABEL": 25,
               "RELATIONSHIP_TARGET_LABEL": 25, "NODE_KEY": 11, "RELATIONSHIP_PROPERTY_TYPE": 6,
               "RELATIONSHIP_PROPERTY_EXISTENCE": 6}


def section(a, b):
    return YAML.split(f"\n{a}:\n")[1].split(f"\n{b}:\n")[0]


class Document(unittest.TestCase):
    def test_header_and_shape(self):
        self.assertIn("schema: https://neo4j.com/docs/ontology-graph-spec/1.2.0/schema.json", YAML)
        self.assertEqual(ontology.document_id(), "tailchain")
        self.assertTrue(YAML.endswith("\n") and not YAML.endswith("\n\n"))

    def test_eleven_node_types_and_27_patterns_over_26_types(self):
        nodes = re.findall(r"^  (\w+):$", section("nodes", "relationships"), re.M)
        self.assertEqual(len(nodes), 11)
        rels = section("relationships", "extensions")
        self.assertEqual(len(re.findall(r"^  \w+:$", rels, re.M)), 27)
        self.assertEqual(len(set(re.findall(r"^    type: (\w+)$", rels, re.M))), 26)

    def test_every_node_and_relationship_has_a_description(self):
        for part in (section("nodes", "relationships"), section("relationships", "extensions")):
            entries = re.split(r"^  (?=\w+:$)", part, flags=re.M)[1:]
            for e in entries:
                self.assertRegex(e, r"(?m)^    description:", e.splitlines()[0])

    def test_keys_per_label(self):
        want = {"Leg": "id", "Airport": "iata", "Aircraft": "tail", "AircraftModel": "code", "Carrier": "code",
                "Bank": "id", "WeatherHour": "id", "ARTCC": "code", "Advisory": "id", "Decision": "id", "Event": "id"}
        body = section("nodes", "relationships")
        for label, key in want.items():
            chunk = re.split(r"^  (?=\w+:$)", body, flags=re.M)
            mine = next(c for c in chunk if c.startswith(label + ":"))
            self.assertIn(key, re.findall(r"^      (\w+):", mine, re.M))
            self.assertRegex(mine, rf"(?s)      {key}:\s*(\{{[^\n]*key: true|\n\s+type: \w+\n\s+key: true)")
            self.assertEqual(len(re.findall(r"key: true", mine)), 1, label)

    def test_decision_is_marked_derived(self):
        m = re.search(r"  Decision:.*?description: >-\n\s+(.+)", YAML, re.S)
        self.assertTrue(m.group(1).startswith("Derived, not source data"))

    def test_leg_properties_equal_the_slice_columns(self):
        legs = re.split(r"^  (?=\w+:$)", section("nodes", "relationships"), flags=re.M)
        leg = next(c for c in legs if c.startswith("Leg:"))
        props = re.findall(r"^      (\w+):", leg, re.M)
        self.assertEqual(props, ["id", "date", "carrier", "flight", "tail", "origin", "dest", "sched_dep_utc",
                                 "sched_arr_utc", "dep_utc", "arr_utc", "dep_delay", "arr_delay", "cancelled",
                                 "cancel_code", "diverted", "late_aircraft_min", "carrier_min", "weather_min",
                                 "nas_min", "security_min"])

    def test_applying_only_to_a_copy(self):
        for p in (DEMO, ROOT / "stores" / "2026-09.rl", ROOT / "stores" / "days" / "2026-09-21.rl"):
            with self.assertRaises(ontology.OntologyError):
                ontology.refuse_committed(p)
        ontology.refuse_committed(ROOT / "stores" / "onto" / "demo.rl")  # a copy under stores/ is fine


@unittest.skipUnless(DEMO.exists(), "bundles/demo.rl missing")
class AppliedToACopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.bundle_before = hashlib.sha256(DEMO.read_bytes()).hexdigest()
        cls.copy = Path(cls.tmp.name) / "onto-demo.rl"
        cls.r = ontology.apply(cls.copy, DEMO)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_217_constraints_by_kind(self):
        self.assertEqual(self.r["constraints_total"], 217)
        self.assertEqual(self.r["constraints"], SPEC_COUNTS)
        self.assertEqual(self.r["constraints_created"], 217)

    def test_171_descriptive_parts_and_25_indexes_beyond_the_default_ones(self):
        self.assertEqual(self.r["descriptive_parts"], 171)
        self.assertEqual(self.r["skipped_by_kind"].get("AMBIGUOUS_RELATIONSHIP_TYPE"), 1)  # SCOPES has two patterns

    def test_far_end_plan_142520_to_2_db_hits(self):
        p = self.r["plans"]
        self.assertEqual((p["inline_far_end"]["before"]["db_hits"], p["inline_far_end"]["after"]["db_hits"]), (142520, 2))
        self.assertEqual((p["unwind_inline_far_end"]["before"]["db_hits"],
                          p["unwind_inline_far_end"]["after"]["db_hits"]), (2850400, 60))
        self.assertEqual((p["anchored"]["before"]["db_hits"], p["anchored"]["after"]["db_hits"]), (40, 40))
        self.assertIn("NodeIndexSeek", p["inline_far_end"]["after"]["operators"])

    def test_report_line_format(self):
        lines = ontology.report_lines(self.r)
        self.assertRegex(lines[0], r"^.+: applied 'tailchain' in \d+ ms: 217 constraints \{NODE_PROPERTY_TYPE 105, .+\}, "
                                   r"171 descriptive parts stored, not enforced$")
        self.assertRegex(lines[1], r"^inline_far_end: [\d.]+ ms / 142520 db hits -> [\d.]+ ms / 2 db hits$")

    def test_a_leg_without_an_id_is_refused_on_the_copy(self):
        self.assertTrue(self.r["leg_without_id_refused"])
        conn = relate.connect(str(self.copy), preview="ontology")
        try:
            conn.autocommit = False
            with self.assertRaises(relate.IntegrityError):
                conn.cursor().execute("CREATE (:Leg {date: date('2026-09-21'), carrier: 'XX', cancelled: false})")
            conn.rollback()
            conn.cursor().execute("CREATE (:Leg {id: '2026-09-21:XX:1:AAA', date: date('2026-09-21'), carrier: 'XX', "
                                  "flight: 1, origin: 'AAA', dest: 'BBB', cancelled: false, "
                                  "sched_dep_utc: localdatetime('2026-09-21T10:00:00'), "
                                  "sched_arr_utc: localdatetime('2026-09-21T11:00:00')})")
            conn.rollback()
        finally:
            conn.close()

    def test_the_committed_bundle_is_untouched(self):
        self.assertEqual(hashlib.sha256(DEMO.read_bytes()).hexdigest(), self.bundle_before)

    def test_existing_copy_is_not_overwritten(self):
        with self.assertRaises(ontology.OntologyError):
            ontology.apply(self.copy, DEMO)


if __name__ == "__main__":
    unittest.main()
