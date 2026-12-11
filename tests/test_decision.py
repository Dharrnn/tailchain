"""graph.attribute / bts_rule_root / trace_end / mask_leg and mcp.decision_chain, per
replicate/_raw/05-decision-logic.md section 8.  (a) real cases on bundles/demo.rl (read-only); (b) fixture cases on
small in-memory paths whose schedules are derived from the real min-turn table so the slack is exactly what the
case needs."""
import datetime as dt
import unittest

from tailchain import graph, mcp

DEMO = "bundles/demo.rl"
TABLE = graph.min_turn_table()
T0 = dt.datetime(2026, 9, 21, 20, 0)
BLOCK = 120
ISO = "%Y-%m-%dT%H:%M:%S"


def explain(db, leg_id, as_of=None):
    res = graph.why(db, leg_id, as_of=as_of)
    return mcp.decision_chain(res, as_of=as_of), res


class RealCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = graph.open_store(DEMO)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def check(self, leg_id, decision, confidence, summary, **extra):
        out, res = explain(self.db, leg_id)
        self.assertEqual(out["decision"], decision)
        self.assertEqual(out["confidence"], confidence)
        self.assertEqual(out["summary"], summary)
        for k, v in extra.items():
            self.assertEqual(out[k], v, k)
        return out, res

    def test_hero_nas_root_three_hops_back(self):
        out, res = self.check(
            "2026-09-21:OH:5376:DCA", "not_controllable", "high",
            "OH5376 DCA→GRR arrived +140 min late; it started 3 flights back (8 h 51 min earlier, scheduled) on "
            "OH5626 RDU→DCA: an air-traffic (NAS) delay of 202 min, so it was not the airline's own delay (BTS: NAS).")
        self.assertEqual(out["root"], {"leg_id": "2026-09-21:OH:5626:RDU", "cause": "NAS", "minutes": 202,
                                       "hops_back": 3, "cancel_code": None, "span_min": 531})
        self.assertEqual(res["reason"], "NAS delay at RDU")
        self.assertEqual([h["role"] for h in out["chain"]], ["root", "inherited", "inherited", "asked"])
        self.assertTrue(out["rules"]["agree"])
        self.assertFalse(out["needs_judgment"])

    def test_carrier_root(self):
        out, _ = self.check(
            "2026-09-20:DL:1018:FLL", "controllable", "high",
            "DL1018 FLL→RDU arrived +377 min late; it started 2 flights back (7 h 53 min earlier, scheduled) on "
            "DL1279 TPA→RDU: a carrier (airline) delay of 392 min, so it was the airline's own delay.")
        self.assertEqual(out["root"]["span_min"], 473)
        self.assertEqual(out["root"]["leg_id"], "2026-09-20:DL:1279:TPA")

    def test_reorigination_on_inherited_hop(self):
        out, _ = self.check(
            "2026-09-21:DL:3161:ATL", "not_controllable", "high",
            "DL3161 ATL→DFW arrived +141 min late; it started 3 flights back (11 h 54 min earlier, scheduled) on "
            "DL1795 PHL→ATL: an air-traffic (NAS) delay of 61 min, so it was not the airline's own delay (BTS: NAS) "
            "(+85 min added on DL2799 BWI→ATL, BTS: NAS 74, carrier 8) "
            "(BTS also codes 36 min NAS delay on this flight itself).")
        self.assertEqual(out["root"]["span_min"], 714)
        self.assertIn("(+85 min added on DL2799 BWI→ATL, BTS: NAS 74, carrier 8)", out["summary"])
        added = [h["added"] for h in out["chain"] if h["added"]]
        self.assertEqual(added, [{"minutes": 85, "bts": "NAS 74, carrier 8"}])

    def test_own_minutes_named_when_traced_back(self):
        # AA2976: the walk stops at an uncoded root, but BTS gives the flight itself 511 carrier minutes: say so.
        out, _ = self.check(
            "2026-09-21:AA:2976:ORD", "untraceable", "low",
            "AA2976 ORD→CLT arrived +615 min late; it started 2 flights back (13 h 12 min earlier, scheduled) on "
            "AA2131 ORD→SAN: a delay of 110 min, but BTS codes that leg late-aircraft as well (or gives no cause), so "
            "the trace stops short of the real start and this data cannot say whether the airline caused it "
            "(BTS also codes 511 min carrier delay on this flight itself).")
        self.assertEqual(out["root"]["hops_back"], 2)

    def test_own_root_hops_zero(self):
        out, _ = self.check(
            "2026-09-21:OH:5626:RDU", "not_controllable", "high",
            "OH5626 RDU→DCA arrived +202 min late; it started on this flight itself: an air-traffic (NAS) delay of "
            "202 min, so it was not the airline's own delay (BTS: NAS).")
        self.assertEqual(out["root"]["hops_back"], 0)
        self.assertEqual(out["root"]["span_min"], 0)
        self.assertEqual([h["role"] for h in out["chain"]], ["asked"])

    def test_diverted_is_not_late(self):
        out, _ = self.check("2026-09-19:AA:1148:PHX", "not_late", "high",
                            "AA1148 PHX→ORD was diverted: BTS records no arrival delay for it, nothing to explain.")
        self.assertFalse(out["needs_judgment"])

    def test_not_late(self):
        self.check("2026-09-21:OH:5395:DCA", "not_late", "high",
                   "OH5395 DCA→CLE arrived -17 min: not late (under 15 min), nothing to explain.")

    def test_inbound_under_15_is_inbound_uncoded(self):
        out, _ = self.check(
            "2026-09-21:YX:3459:IAD", "untraceable", "low",
            "YX3459 IAD→PWM arrived +178 min late; BTS codes 178 min of it late aircraft, but the inbound YX3522 "
            "PWM→IAD arrived -5 min (under 15 late), so the trace ends there and this data cannot say whether the "
            "airline caused it.", end="inbound_uncoded")
        self.assertIsNone(out["root"])

    def test_no_earlier_leg_is_no_link(self):
        self.check(
            "2026-09-21:AA:1008:DFW", "untraceable", "low",
            "AA1008 DFW→ATL arrived +323 min late; BTS codes 287 min of it late aircraft, but no earlier leg on this "
            "aircraft is in the data, so the trace ends there and this data cannot say whether the airline caused it "
            "(BTS also codes 26 min NAS delay on this flight itself).", end="no_link")

    def test_cancelled_anchor_with_code(self):
        out, _ = self.check(
            "2026-09-19:AA:1873:SLC", "controllable", "high",
            "AA1873 SLC→ORD was cancelled; it started on this flight itself: cancelled (BTS code A, carrier), so it "
            "was the airline's own delay.")
        self.assertEqual(out["root"]["cancel_code"], "A")
        self.assertIsNone(out["root"]["minutes"])

    def test_as_of_before_departure(self):
        out, _ = explain(self.db, "2026-09-20:DL:1018:FLL", as_of="2026-09-20T12:00:00")
        self.assertEqual(out["decision"], "not_yet_known")
        self.assertEqual(out["confidence"], "high")
        self.assertEqual(out["summary"], "As of 2026-09-20T12:00:00, DL1018 FLL→RDU (scheduled 2026-09-20T19:06:00) "
                                         "has not flown yet: outcome not known.")

    def test_as_of_between_departure_and_arrival(self):
        out, _ = explain(self.db, "2026-09-20:DL:1018:FLL", as_of="2026-09-21T02:00:00")
        self.assertEqual(out["decision"], "not_yet_known")
        self.assertEqual(out["summary"], "As of 2026-09-21T02:00:00, DL1018 FLL→RDU (scheduled 2026-09-20T19:06:00) "
                                         "has departed but not landed yet: outcome not known.")

    def test_as_of_after_arrival_answers_normally(self):
        out, _ = explain(self.db, "2026-09-20:DL:1018:FLL", as_of="2026-09-21T06:00:00")
        self.assertEqual(out["decision"], "controllable")
        self.assertEqual(out["root"]["leg_id"], "2026-09-20:DL:1279:TPA")

    def test_unknown_leg(self):
        out, res = explain(self.db, "2026-09-20:ZZ:1:AAA")
        self.assertFalse(res["found"])
        self.assertEqual(out["decision"], "untraceable")
        self.assertEqual(out["summary"], "No leg 2026-09-20:ZZ:1:AAA in this store.")


# ---------------------------------------------------------------- fixtures: small in-memory paths

def mt(carrier, airport):
    return graph.min_turn_for(TABLE, carrier, airport)


def make_path(legs, slacks):
    """legs: anchor first, then each upstream leg (dicts: carrier, flight, origin, dest, arr_delay, ...).
    slacks[i]: scheduled turn slack (minutes beyond the learned minimum turn) between legs[i+1] and legs[i].
    Returns rows shaped like why_late.cypher plus hops, schedules built from T0 backwards."""
    rows, dep = [], T0
    for i, spec in enumerate(legs):
        arr = dep + dt.timedelta(minutes=BLOCK)
        row = {"hops": i, "leg_id": f"2026-09-21:{spec['carrier']}:{spec['flight']}:{spec['origin']}",
               "tail": "N1", "sched_dep_utc": dep.strftime(ISO), "sched_arr_utc": arr.strftime(ISO),
               "dep_delay": None, "arr_delay": None, "cancelled": False, "cancel_code": None,
               "late_aircraft_min": None, "carrier_min": None, "weather_min": None, "nas_min": None,
               "security_min": None, **spec}
        row["flight"] = str(spec["flight"])
        rows.append(row)
        if i < len(slacks):
            gap = mt(spec["carrier"], spec["origin"]) + slacks[i]
            dep = dep - dt.timedelta(minutes=gap + BLOCK)
    return rows


def leg(carrier, flight, origin, dest, **kw):
    return {"carrier": carrier, "flight": flight, "origin": origin, "dest": dest, **kw}


def ask(path):
    res = {"leg_id": path[0]["leg_id"], "found": True, **graph.attribute(path)}
    return mcp.decision_chain(res), res


class FixtureCases(unittest.TestCase):
    def test_cancelled_upstream_is_the_root(self):
        # AA1234 <- AA100 cancelled (C); the cancellation is 5 h earlier and the anchor is 120 min late.
        path = make_path([leg("AA", 1234, "PHL", "ORD", arr_delay=120, dep_delay=120, late_aircraft_min=120),
                          leg("AA", 100, "ORD", "PHL", cancelled=True, cancel_code="C")], [120])
        out, res = ask(path)
        self.assertEqual(res["root"]["leg_id"], "2026-09-21:AA:100:ORD")
        self.assertEqual(res["reason"], "cancelled upstream (C)")
        self.assertEqual(out["decision"], "not_controllable")
        self.assertEqual(out["root"]["cause"], "NAS")
        self.assertEqual(out["root"]["cancel_code"], "C")
        self.assertEqual(out["root"]["hops_back"], 1)
        self.assertEqual(path[1]["bts"], "agrees")

    def test_cancelled_25h_back_is_not_blamed(self):
        path = make_path([leg("AA", 1234, "PHL", "ORD", arr_delay=120, dep_delay=120, late_aircraft_min=120),
                          leg("AA", 100, "ORD", "PHL", cancelled=True, cancel_code="C")], [1500])
        anchor_dep = graph._mins(path[0]["sched_dep_utc"]) - graph._mins(path[1]["sched_dep_utc"])
        self.assertGreater(anchor_dep, 1440)
        out, res = ask(path)
        self.assertIsNone(res["root"])
        self.assertEqual(res["end"], "inbound_cancelled")
        self.assertEqual(out["decision"], "untraceable")
        self.assertIsNone(out["root"])

    def test_cancelled_behind_an_on_time_leg_is_not_blamed(self):
        path = make_path([leg("AA", 1234, "PHL", "ORD", arr_delay=120, dep_delay=120, late_aircraft_min=120),
                          leg("AA", 101, "ORD", "PHL", arr_delay=-3, dep_delay=0),
                          leg("AA", 100, "PHL", "ORD", cancelled=True, cancel_code="C")], [60, 60])
        out, res = ask(path)
        self.assertIsNone(res["root"])
        self.assertEqual(res["end"], "inbound_uncoded")
        self.assertEqual(out["decision"], "untraceable")

    def test_bts_disagrees_with_the_root(self):
        # AA702 arrived +40 with BTS coding only late aircraft (no own cause): inferred, cause unknown.
        path = make_path([leg("AA", 703, "DFW", "LAX", arr_delay=50, dep_delay=45, late_aircraft_min=45),
                          leg("AA", 702, "ORD", "DFW", arr_delay=40, dep_delay=40, late_aircraft_min=40,
                              carrier_min=0, weather_min=0, nas_min=0, security_min=0)], [0])
        out, res = ask(path)
        self.assertEqual(res["root"]["leg_id"], "2026-09-21:AA:702:ORD")
        self.assertEqual(res["reason"], "inferred; BTS coded late aircraft delay 40 min at ORD")
        self.assertEqual(out["root"]["cause"], "unknown")
        self.assertEqual(out["decision"], "untraceable")
        self.assertEqual(out["confidence"], "low")
        self.assertTrue(out["needs_judgment"])
        self.assertEqual(path[1]["bts"], "disagrees")

    def test_absorbed_inbound_then_own_root(self):
        # DL302 arrives +40 into a turn with 60 min of slack: all 40 absorbed; DL303 then has its own carrier cause.
        path = make_path([leg("DL", 303, "ATL", "MCO", arr_delay=25, dep_delay=20, late_aircraft_min=0, carrier_min=20),
                          leg("DL", 302, "MCO", "ATL", arr_delay=40, dep_delay=40, carrier_min=40, late_aircraft_min=0)],
                         [60])
        out, res = ask(path)
        self.assertEqual((path[1]["absorbed_min"], path[1]["passed_min"]), (40, 0))
        self.assertIsNone(res["root"])
        self.assertEqual(res["end"], "absorbed_by_turn")
        self.assertEqual(res["reason"], "no upstream cause: the delay is absorbed by turns")
        self.assertEqual(out["decision"], "controllable")
        self.assertEqual(out["root"]["leg_id"], "2026-09-21:DL:303:ATL")
        self.assertEqual(out["root"]["hops_back"], 0)
        self.assertEqual(out["root"]["cause"], "carrier")
        self.assertEqual(out["root"]["minutes"], 20)
        self.assertIn("it started on this flight itself", out["summary"])

    def test_soft_and_hard_roots_differ(self):
        # delay 70 starts at UA201 (carrier) and is passed on through UA202 (own weather 30, no late aircraft)
        path = make_path([leg("UA", 203, "DEN", "SFO", arr_delay=100, dep_delay=95, late_aircraft_min=100),
                          leg("UA", 202, "ORD", "DEN", arr_delay=80, dep_delay=75, late_aircraft_min=0,
                              carrier_min=30),
                          leg("UA", 201, "IAH", "ORD", arr_delay=70, dep_delay=70, carrier_min=70,
                              late_aircraft_min=0)], [0, 0])
        out, res = ask(path)
        self.assertEqual(res["root"]["leg_id"], "2026-09-21:UA:201:IAH")
        self.assertEqual(out["rules"]["hard_root"]["leg_id"], "2026-09-21:UA:202:ORD")
        self.assertFalse(out["rules"]["agree"])
        self.assertEqual(out["decision"], "controllable")
        self.assertEqual(out["confidence"], "medium")
        self.assertTrue(out["needs_judgment"])

    def test_carry_arithmetic_uses_learned_min_turn(self):
        path = make_path([leg("AA", 2, "ORD", "DEN", arr_delay=0),
                          leg("AA", 1, "DEN", "ORD", arr_delay=50)], [20])
        graph.attribute(path)
        up = path[1]
        self.assertEqual(up["min_turn_min"], mt("AA", "ORD"))
        self.assertEqual(up["slack_min"], 20)
        self.assertEqual(up["turn_gap_min"], mt("AA", "ORD") + 20)
        self.assertEqual((up["absorbed_min"], up["passed_min"]), (20, 30))

    def test_not_late_below_threshold(self):
        path = make_path([leg("AA", 2, "ORD", "DEN", arr_delay=14)], [])
        res = graph.attribute(path)
        self.assertEqual(res["status"], "not late")
        self.assertEqual(path[0]["bts"], "none")


class SmallFunctions(unittest.TestCase):
    def test_trace_end_names(self):
        a = {"arr_delay": 50, "cancelled": False}
        self.assertEqual(graph.trace_end([a]), "no_link")
        self.assertEqual(graph.trace_end([a, {"cancelled": True, "arr_delay": None}]), "inbound_cancelled")
        self.assertEqual(graph.trace_end([a, {"cancelled": False, "arr_delay": None}]), "inbound_diverted")
        self.assertEqual(graph.trace_end([a, {"cancelled": False, "arr_delay": 14}]), "inbound_uncoded")
        self.assertEqual(graph.trace_end([a, {"cancelled": False, "arr_delay": 15}]), "absorbed_by_turn")

    def test_bts_rule_root(self):
        def u(arr, la=None, cancelled=False):
            return {"arr_delay": arr, "late_aircraft_min": la, "cancelled": cancelled}
        anchor = u(90)
        self.assertIsNone(graph.bts_rule_root([anchor]))
        self.assertIsNone(graph.bts_rule_root([anchor, u(10)]))                           # inbound not late
        self.assertIs((p := [anchor, u(60, 60), u(50, 5), u(40, 40)])[2], graph.bts_rule_root(p))  # first w/o late aircraft
        p = [anchor, u(60, 60), u(50, 50)]
        self.assertIs(graph.bts_rule_root(p), p[-1])                                      # all inherited: the last late one
        p = [anchor, u(60, 60), u(None, None, cancelled=True), u(50, 0)]
        self.assertIs(graph.bts_rule_root(p), p[2])                                       # a cancellation roots it
        p = [anchor, u(60, 60), u(5), u(50, 0)]
        self.assertIs(graph.bts_rule_root(p), p[1])                                       # stops at the first on-time leg

    def test_mask_leg_hides_future_outcomes(self):
        base = {"sched_dep_utc": "2026-09-20T10:00:00", "sched_arr_utc": "2026-09-20T12:00:00",
                "dep_utc": "2026-09-20T10:30:00", "arr_utc": "2026-09-20T12:45:00", "dep_delay": 30, "arr_delay": 45,
                "cancelled": False, "cancel_code": None, "late_aircraft_min": 45, "carrier_min": 0,
                "weather_min": 0, "nas_min": 0, "security_min": 0}
        before = graph.mask_leg(base, "2026-09-20T09:00:00")
        self.assertEqual(before["status"], "scheduled")
        self.assertIsNone(before["dep_delay"])
        self.assertIsNone(before["arr_delay"])
        self.assertIsNone(before["late_aircraft_min"])
        gap = graph.mask_leg(base, "2026-09-20T10:15:00")           # past sched dep, before actual dep
        self.assertEqual(gap["status"], "unknown")
        mid = graph.mask_leg(base, "2026-09-20T11:00:00")
        self.assertEqual(mid["status"], "departed")
        self.assertEqual(mid["dep_delay"], 30)
        self.assertIsNone(mid["arr_delay"])
        after = graph.mask_leg(base, "2026-09-20T13:00:00")
        self.assertEqual(after["status"], "arrived")
        self.assertEqual((after["arr_delay"], after["late_aircraft_min"]), (45, 45))
        self.assertEqual(base["arr_delay"], 45)                      # the input is not mutated

    def test_mask_leg_cancellation_known_only_from_scheduled_departure(self):
        base = {"sched_dep_utc": "2026-09-20T10:00:00", "sched_arr_utc": "2026-09-20T12:00:00", "cancelled": True,
                "cancel_code": "B", "dep_utc": None, "arr_utc": None, "dep_delay": None, "arr_delay": None}
        early = graph.mask_leg(base, "2026-09-20T09:59:00")
        self.assertFalse(early["cancelled"])
        self.assertIsNone(early["cancel_code"])
        self.assertEqual(early["status"], "scheduled")
        late = graph.mask_leg(base, "2026-09-20T10:00:00")
        self.assertTrue(late["cancelled"])
        self.assertEqual((late["status"], late["cancel_code"]), ("cancelled", "B"))


if __name__ == "__main__":
    unittest.main()
