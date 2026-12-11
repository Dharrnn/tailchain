"""Codeshare (marketed) flight numbers and plain cause labels, against bundles/demo.rl."""
import json
import unittest

from tests.test_cli_mcp import call, init, mcp_session, tc

NOTE = ("note: AA5376 is sold by American Airlines (AA) and operated by PSA Airlines (OH) as OH5376; "
        "answering for 2026-09-21:OH:5376:DCA")


def tool(name, args):
    msgs, _ = mcp_session([init(), call(2, name, args)])
    return msgs[-1]["result"]


class CodeshareCli(unittest.TestCase):
    def test_marketed_number_resolves_with_note(self):
        lines = tc("why", "AA5376", "--date", "2026-09-21").stdout.splitlines()
        self.assertEqual(lines[0], NOTE)
        self.assertTrue(lines[1].startswith("decision: "))
        self.assertIn("OH5376 DCA→GRR", lines[2])

    def test_dl_marketed_regional(self):
        p = tc("why", "DL5863", "--date", "2026-09-21")
        self.assertIn("is sold by Delta Air Lines (DL) and operated by Republic Airline (YX) as YX5863", p.stdout.splitlines()[0])

    def test_operating_number_has_no_note(self):
        out = tc("why", "OH5376", "--date", "2026-09-21").stdout
        self.assertTrue(out.startswith("decision: "))
        self.assertNotIn("note:", out)

    def test_unknown_number_still_errors(self):
        p = tc("why", "AA9999", "--date", "2026-09-21")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("no leg AA9999", p.stderr)


class CodeshareMcp(unittest.TestCase):
    def test_why_late_marketed_as_is_last_key(self):
        r = tool("why_late", {"flight": "AA5376", "date": "2026-09-21"})["structuredContent"]
        self.assertEqual(r["marketed_as"], {"flight": "AA5376", "operated_as": "OH5376",
                                            "leg_id": "2026-09-21:OH:5376:DCA"})
        self.assertEqual(list(r)[-1], "marketed_as")
        self.assertEqual(list(r)[-2], "store")
        self.assertEqual(r["leg_id"], "2026-09-21:OH:5376:DCA")

    def test_operating_has_no_marketed_as(self):
        r = tool("why_late", {"flight": "OH5376", "date": "2026-09-21"})["structuredContent"]
        self.assertNotIn("marketed_as", r)

    def test_flight_lookup_falls_back(self):
        r = tool("flight_lookup", {"flight": "AA5376", "date": "2026-09-21"})["structuredContent"]
        self.assertEqual(r["legs"][0]["leg_id"], "2026-09-21:OH:5376:DCA")
        self.assertEqual(r["marketed_as"]["operated_as"], ["OH5376"])


class CauseLabels(unittest.TestCase):
    def test_root_cause_label(self):
        r = tool("why_late", {"flight": "OH5376", "date": "2026-09-21"})["structuredContent"]
        self.assertEqual(r["root"]["cause"], "NAS")
        self.assertEqual(r["root"]["cause_label"], "air traffic (NAS): not the airline's")
        self.assertNotIn("cancel_code_meaning", r["root"])

    def test_description_sentence(self):
        msgs, _ = mcp_session([init(), {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}])
        d = next(t for t in msgs[-1]["result"]["tools"] if t["name"] == "why_late")["description"]
        self.assertIn("BTS cancel codes A-D apply only to cancellations; a delay's cause is root.cause_label.", d)

    def test_unit_labels(self):
        from tailchain import mcp
        r = mcp._labelled_root({"cause": "weather", "cancel_code": "B", "cancelled": True})
        self.assertEqual(r["cause_label"], "weather: not the airline's")
        self.assertEqual(r["cancel_code_meaning"], "B weather")
        self.assertEqual(mcp._labelled_root({"cause": "unknown"})["cause_label"], "unknown: the data cannot tell")



class TailBreakAndCoverage(unittest.TestCase):
    def test_tail_break_sentence_cli_and_mcp(self):
        out = tc("why", "F93283", "--date", "2026-09-21").stdout
        want = ("this aircraft's previous leg in the data, F91267 SLC→LAX (2026-09-21:F9:1267:SLC), does not connect "
                "to DFW (an aircraft swap or a conflicting tail record), so the trace ends there and this data "
                "cannot say whether the airline caused it")
        self.assertIn(want, out)
        self.assertNotIn("no earlier leg", out)
        r = tool("why_late", {"flight": "F93283", "date": "2026-09-21"})["structuredContent"]
        self.assertEqual(r["end"], "tail_break")
        self.assertIn(want, r["summary"])

    def test_tail_break_overlap_sentence(self):
        want = ("this aircraft's previous leg in the data, OH5144 RIC→CLT (2026-09-21:OH:5144:RIC), is scheduled to land "
                "at CLT at 20:29Z, after this flight's 19:30Z departure (an aircraft swap or overlapping schedule "
                "records), so the trace ends there and this data cannot say whether the airline caused it")
        out = tc("why", "2026-09-21:OH:5470:CLT").stdout
        self.assertIn(want, out)
        self.assertNotIn("does not connect", out)
        r = tool("why_late", {"leg_id": "2026-09-21:OH:5470:CLT"})["structuredContent"]
        self.assertEqual(r["end"], "tail_break")
        self.assertIn(want, r["summary"])

    def test_other_legs(self):
        self.assertIn("tail_break", tc("why", "2026-09-21:WN:22:DAL", "--json").stdout)
        self.assertIn("not late", tc("why", "F92547", "--date", "2026-09-21").stdout)

    def test_unknown_leg_id_exits_1(self):
        p = tc("why", "2026-09-21:ZZ:1:AAA")
        self.assertEqual(p.returncode, 1)
        self.assertIn("no leg 2026-09-21:ZZ:1:AAA in this store", p.stdout)

    def test_mcp_coverage_error(self):
        want = ("store bundles/demo.rl covers 2026-09-19..2026-09-23; no data for 2026-10-01 "
                "(leg dates are scheduled local departure dates)")
        for name in ("why_late", "flight_lookup"):
            r = tool(name, {"flight": "DL1018", "date": "2026-10-01"})
            self.assertTrue(r["isError"])
            self.assertEqual(json.loads(r["content"][0]["text"])["error"], want)


if __name__ == "__main__":
    unittest.main()
