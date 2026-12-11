"""CLI and MCP checks against bundles/demo.rl (stdlib unittest; the MCP server is driven over stdio)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / ".venv" / "bin" / "python"
ENV = {"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin"}


def tc(*argv, stdin=None):
    return subprocess.run([str(PY), "-m", "tailchain.cli", *argv], cwd=ROOT, env=ENV, input=stdin,
                          capture_output=True, text=True, timeout=300)


def mcp_session(messages, *extra):
    p = tc("mcp", *extra, stdin="\n".join(json.dumps(m) if not isinstance(m, str) else m for m in messages) + "\n")
    return [json.loads(line) for line in p.stdout.splitlines()], p


def init(version="2025-11-25"):
    return {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": version}}


def call(i, name, args):
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": args}}


class CliTests(unittest.TestCase):
    def test_blast(self):
        p = tc("blast", "--airport", "PHL", "--from", "2026-09-21T14:00:00", "--to", "2026-09-21T18:00:00")
        lines = p.stdout.splitlines()
        self.assertEqual(lines[0], "PHL within 300 km: 20 airports; 85 departures cancelled "
                                   "2026-09-21T14:00:00→2026-09-21T18:00:00")
        self.assertEqual(lines[1], "  2026-09-21:YX:3606:EWR EWR 2026-09-21T14:00:00 cancelled (NAS); "
                                   "4 downstream legs in 1-4 hops")
        self.assertEqual(lines[2], "    +1 2026-09-21:YX:3502:EYW EYW→EWR 2026-09-21T18:20:00")

    def test_origins(self):
        p = tc("origins", "--airport", "ATL", "--date", "2026-09-21")
        self.assertEqual(p.stdout.strip(), "ATL 2026-09-21: 127 late-aircraft departures, 7545 min; carrier 21.4%, "
                         "NAS 50.3%, weather 3.8%, untraceable 24.4%; top root airport ATL")

    def test_worst_root(self):
        p = tc("worst-root", "--centre", "ATL", "--date", "2026-09-21")
        self.assertRegex(p.stdout, r"^\d+ airports 2026-09-21: \d+ late-aircraft departures; worst root "
                                   r"2026-09-21:\S+ \(\w+\) explains \d+ min over \d+ legs\n$")

    def test_no_coverage_exit_2(self):
        p = tc("origins", "--airport", "ATL", "--date", "2026-10-05")
        self.assertEqual(p.returncode, 2)
        self.assertIn("no data for 2026-10-05", p.stderr)

    def test_precedents_summary(self):
        p = tc("precedents", "2026-09-21:OH:5376:DCA")
        self.assertEqual(p.stdout.strip(), (
            "Decided before why:2026-09-21:OH:5376:DCA (not_controllable): 126 rooted at RDU (43 controllable, "
            "83 not_controllable); 74 NAS at RDU (74 not_controllable); 17 citing FAA program 20260921-136 "
            "(17 not_controllable); 5 about N613NN's earlier flights (1 controllable, 3 not_controllable, "
            "1 untraceable)."))


class ClaimTests(unittest.TestCase):
    def test_claim_counts(self):
        with tempfile.TemporaryDirectory() as d:
            p = tc("claim", "--flight", "OH5376", "--date", "2026-09-21", "--out", str(Path(d) / "claim.rl"))
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertRegex(p.stdout.splitlines()[0], r"claim\.rl: the claim for 2026-09-21:OH:5376:DCA "
                             r"\(not_controllable\) from bundles/demo\.rl, 14 nodes and 15 relationships, sha256 [0-9a-f]{64}$")

    def test_memory_refuses_public_store(self):
        p = tc("mcp", "--memory", "bundles/x", stdin="")
        self.assertNotEqual(p.returncode, 0)


class McpTests(unittest.TestCase):
    def test_initialize_and_tools(self):
        out, _ = mcp_session([init("2025-03-26"), {"jsonrpc": "2.0", "method": "notifications/initialized"},
                              {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                              {"jsonrpc": "2.0", "id": 3, "method": "ping"},
                              {"jsonrpc": "2.0", "id": 4, "method": "nope"}, "{bad"])
        self.assertEqual(len(out), 5)  # the notification gets no reply
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(out[0]["result"]["serverInfo"], {"name": "tailchain", "version": "0.1.0"})
        tools = out[1]["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["why_late", "blast_radius", "flight_lookup",
                                                      "origins_at", "worst_root", "precedents", "search_context", "similar_delays", "what_if_on_time",
                                                      "knock_on_alerts"])
        self.assertTrue(all(t["annotations"] == {"readOnlyHint": True} for t in tools))
        self.assertTrue(all("outputSchema" not in t for t in tools))  # below 2025-06-18
        self.assertEqual(out[2]["result"], {})
        self.assertEqual(out[3]["error"]["code"], -32601)
        self.assertEqual(out[4]["error"]["code"], -32700)

    def test_unlisted_protocol_gets_latest(self):
        out, _ = mcp_session([init("1999-01-01"), {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}])
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-11-25")
        self.assertIn("outputSchema", out[1]["result"]["tools"][0])

    def test_why_late_keys_and_structured(self):
        out, _ = mcp_session([init(), call(2, "why_late", {"flight": "OH5376", "date": "2026-09-21"})])
        r = out[1]["result"]
        self.assertFalse(r["isError"])
        body = json.loads(r["content"][0]["text"])
        self.assertEqual(list(body), ["decision", "summary", "root", "confidence", "verify", "needs_judgment", "end",
                                      "chain", "rules", "open", "leg_id", "found", "status", "reason", "path",
                                      "evidence", "store"])
        self.assertEqual(r["structuredContent"], body)
        self.assertEqual(body["decision"], "not_controllable")
        self.assertEqual(body["root"]["leg_id"], "2026-09-21:OH:5626:RDU")
        self.assertEqual([c["leg_id"] for c in body["chain"]],
                         ["2026-09-21:OH:5626:RDU", "2026-09-21:OH:5501:DCA", "2026-09-21:OH:5501:ALB",
                          "2026-09-21:OH:5376:DCA"])
        self.assertEqual(body["store"], "bundles/demo.rl")

    def test_no_structured_content_before_2025_06_18(self):
        out, _ = mcp_session([init("2025-03-26"), call(2, "why_late", {"leg_id": "2026-09-21:OH:5376:DCA"})])
        self.assertNotIn("structuredContent", out[1]["result"])

    def test_arg_error_verbatim(self):
        out, _ = mcp_session([init(), call(2, "why_late", {"flight": "5376"})])
        r = out[1]["result"]
        self.assertTrue(r["isError"])
        self.assertEqual(json.loads(r["content"][0]["text"]), {"error": (
            "why_late: missing date (needed with flight); or pass leg_id. "
            "date: YYYY-MM-DD, the scheduled local departure date")})

    def test_bare_number_candidates(self):
        out, _ = mcp_session([init(), call(2, "why_late", {"flight": "1018", "date": "2026-09-20"})])
        r = out[1]["result"]
        self.assertTrue(r["isError"])
        body = json.loads(r["content"][0]["text"])
        self.assertIn("2026-09-20:DL:1018:FLL", body["candidates"])
        self.assertTrue(body["error"].startswith("flight 1018 has no carrier code: pass carrier, or one candidate's "
                                                 "leg_id. 1018 on 2026-09-20: AA1018 PHX→DFW (2026-09-20:AA:1018:PHX)"))

    def test_unknown_tool_is_protocol_error(self):
        out, _ = mcp_session([init(), call(2, "record_decision", {"leg_id": "2026-09-21:OH:5376:DCA"})])
        self.assertEqual(out[1]["error"]["code"], -32602)
        self.assertEqual(out[1]["error"]["message"], "unknown tool record_decision: it writes, so it is listed only "
                                                     "when the server runs with --memory DIR")

    def test_at_risk_not_offered(self):
        # no trained model in this rebuild, so the tool is not listed and calling it is a protocol error
        out, _ = mcp_session([init(), {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                              call(3, "at_risk", {"at": "2026-09-21T12:00:00Z"})])
        self.assertNotIn("at_risk", [t["name"] for t in out[1]["result"]["tools"]])
        self.assertIn("error", out[2])

    def test_origins_blast_flight_lookup(self):
        out, _ = mcp_session([
            init(), call(2, "origins_at", {"airport": "ATL", "date": "2026-09-21"}),
            call(3, "blast_radius", {"airport": "PHL", "from": "2026-09-21T14:00:00", "to": "2026-09-21T18:00:00"}),
            call(4, "flight_lookup", {"flight": "1018", "date": "2026-09-20"}),
            call(5, "worst_root", {"centre": "ATL", "date": "2026-09-21"})])
        o = json.loads(out[1]["result"]["content"][0]["text"])
        self.assertEqual((o["late_aircraft_departures"], o["late_aircraft_minutes"], o["top_root_airport"]),
                         (127, 7545, "ATL"))
        b = json.loads(out[2]["result"]["content"][0]["text"])
        self.assertEqual((b["airports_total"], b["cancelled_total"], len(b["cancelled"])), (20, 85, 50))
        f = json.loads(out[3]["result"]["content"][0]["text"])
        self.assertEqual(f["legs_total"], 4)
        w = json.loads(out[4]["result"]["content"][0]["text"])
        self.assertTrue(w["worst"]["root_leg_id"].startswith("2026-09-21:"))

    def test_precedents(self):
        out, _ = mcp_session([init(), call(2, "precedents", {"flight": "OH5376", "date": "2026-09-21"})])
        body = json.loads(out[1]["result"]["content"][0]["text"])
        self.assertEqual([g["by"] for g in body["groups"]][:2], ["root_airport", "same_cause"])
        self.assertEqual(body["groups"][0]["total"], 126)
        self.assertEqual(body["groups"][1]["key"], "NAS at RDU")

    def test_record_decision_with_memory(self):
        with tempfile.TemporaryDirectory() as d:
            mem = str(Path(d) / "mem")
            out, p = mcp_session([init(), {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                                  call(3, "record_decision", {"leg_id": "2026-09-21:OH:5376:DCA"}),
                                  call(4, "record_decision", {"leg_id": "2026-09-21:OH:5376:DCA"}),
                                  call(5, "precedents", {"leg_id": "2026-09-21:OH:5376:DCA"})], "--memory", mem)
            self.assertEqual(out[1]["result"]["tools"][-1]["name"], "record_decision")
            self.assertEqual(len(out[1]["result"]["tools"]), 11)
            a, b = (json.loads(out[i]["result"]["content"][0]["text"]) for i in (2, 3))
            self.assertEqual((a["seq"], b["seq"]), (1, 2))
            self.assertEqual(a["decision_id"], "why:2026-09-21:OH:5376:DCA@agent")
            pr = json.loads(out[4]["result"]["content"][0]["text"])
            self.assertTrue(pr["summary"].startswith("You asked about this before: 1 (1 not_controllable). "))


if __name__ == "__main__":
    unittest.main()


class ReviewRegressionTests(unittest.TestCase):
    """Fixes from the pre-release code review."""

    def test_claim_refuses_committed_bundle(self):
        before = (ROOT / "bundles" / "demo.rl").stat().st_size
        p = tc("claim", "--flight", "OH5376", "--date", "2026-09-21", "--out", "bundles/demo.rl")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual((ROOT / "bundles" / "demo.rl").stat().st_size, before)

    def test_decisions_refuses_committed_bundle(self):
        mtime = (ROOT / "bundles" / "demo.rl").stat().st_mtime_ns
        p = tc("decisions", "--store", "bundles/demo.rl")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("refusing to rewrite a committed bundle", p.stderr)
        self.assertEqual((ROOT / "bundles" / "demo.rl").stat().st_mtime_ns, mtime)

    def test_malformed_params_do_not_kill_the_server(self):
        out, p = mcp_session([{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": ["x"]},
                              {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": ["a"]}},
                              {"jsonrpc": "2.0", "id": 3, "method": "ping"}])
        self.assertEqual(out[0]["error"]["code"], -32602)
        self.assertEqual(out[1]["error"]["code"], -32602)
        self.assertEqual(out[2]["result"], {})  # still alive

    def test_record_decision_refuses_unknown_leg(self):
        with tempfile.TemporaryDirectory() as d:
            mem = str(Path(d) / "mem")
            out, _ = mcp_session([init(), call(2, "record_decision", {"leg_id": "2026-09-21:ZZ:1:AAA"})],
                                 "--memory", mem)
            self.assertTrue(out[1]["result"]["isError"])
            self.assertIn("nothing was written", out[1]["result"]["content"][0]["text"])
            self.assertFalse(Path(mem).exists())
