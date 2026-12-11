"""Full-text SEARCH over FAA programs, then the graph (queries/search_advisories.cypher)."""
import json
import subprocess
import unittest
from pathlib import Path

from tailchain import graph, search

ROOT = Path(__file__).resolve().parent.parent


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = graph.open_store(ROOT / "bundles" / "demo.rl")

    def test_thunderstorms_chicago_finds_the_ord_ground_stop(self):
        rows = search.search(self.db, "thunderstorms chicago", 5)
        ord_stop = next(r for r in rows if r["advisory"] == "20260919-020")
        self.assertEqual((ord_stop["type"], ord_stop["airport"], ord_stop["reason"]), ("GS", "ORD", "THUNDERSTORMS"))
        self.assertEqual(ord_stop["waited"], 60)
        self.assertEqual(ord_stop["decisions_citing"], 179)

    def test_hero_ground_stop_by_airport_name(self):
        rows = search.search(self.db, "Reagan Washington volume", 5)
        self.assertIn("20260921-136", [r["advisory"] for r in rows])

    def test_empty_query_refused(self):
        with self.assertRaises(ValueError):
            search.search(self.db, "  ", 5)

    def test_mcp_tool_listed_and_answers(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "search_context", "arguments": {"q": "thunderstorms chicago", "limit": 3}}}]
        p = subprocess.run([str(ROOT / "tailchain.sh"), "mcp", "--store", "bundles/demo.rl"], cwd=ROOT, text=True,
                           input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, timeout=120)
        out = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertIn("search_context", [t["name"] for t in out[1]["result"]["tools"]])
        body = json.loads(out[2]["result"]["content"][0]["text"])
        self.assertIn("20260919-020", [r["advisory"] for r in body["programs"]])


if __name__ == "__main__":
    unittest.main()
