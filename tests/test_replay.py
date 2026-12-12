"""Live replay and watch (tailchain/live.py, design notes 07 §5, 13 "live"): the knock-on rule, blanking, events,
scoring, the baseline, the store guard, the in-memory replay's acceptance numbers (15 §6) and one end-to-end run of
`tailchain replay` + `tailchain watch` through `relate serve --read-only=live` (about 10 s)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tailchain import graph, live  # noqa: E402

PY = ROOT / ".venv" / "bin" / "python"
DEMO = ROOT / "bundles" / "demo.rl"
DAY = "2026-09-21"
HERO = ("[21:30Z] OH5626 RDU→DCA departed +206 -> OH5501 DCA→ALB sched 20:24Z +190 carried (overdue); "
        "OH5501 ALB→DCA sched 22:26Z +190 carried (0 h 56 min ahead); "
        "OH5376 DCA→GRR sched 00:58Z +178 carried (3 h 28 min ahead)")
FLAT = {"carrier_airport": {}, "carrier": {}, "global": 50}
ENV = {"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin", "RELATE_TELEMETRY": "off"}


def down(i, gap, **kw):
    return {"hops": i, "leg_id": f"L{i}", "carrier": "XX", "flight": str(i), "origin": "AAA", "dest": "BBB",
            "sched_dep_utc": f"2026-09-21T2{i}:00:00", "gap_min": gap, "dep_delay": None, "arr_delay": None,
            "cancelled": False, **kw}


def seed(**kw):
    return {"leg_id": "S", "carrier": "XX", "flight": "1", "origin": "CCC", "dest": "AAA",
            "sched_dep_utc": "2026-09-21T18:00:00", "dep_delay": None, "arr_delay": None, "cancelled": False,
            "cancel_code": None, "downstream": [], **kw}


class KnockOnRule(unittest.TestCase):
    def test_seed_of_206_carries_200_200_198_then_absorbed(self):
        s = seed(dep_delay=206, downstream=[down(1, 56), down(2, 50), down(3, 52), down(4, 300), down(5, 50)])
        flags = live.knock_on(s, {}, graph._mins("2026-09-21T20:30:00"), FLAT)
        self.assertEqual([f["carried_min"] for f in flags], [200, 200, 198])
        self.assertEqual([f["lead_min"] for f in flags], [30, 90, 150])

    def test_stops_at_departed_or_cancelled_and_flags_once(self):
        s = seed(dep_delay=100, downstream=[down(1, 50), down(2, 50, dep_delay=0), down(3, 50)])
        flagged = {}
        self.assertEqual([f["leg_id"] for f in live.knock_on(s, flagged, 0, FLAT)], ["L1"])
        self.assertEqual(live.knock_on(s, flagged, 0, FLAT), [])  # L1 already flagged in this run
        s = seed(dep_delay=100, downstream=[down(1, 50, cancelled=True), down(2, 50)])
        self.assertEqual(live.knock_on(s, {}, 0, FLAT), [])

    def test_cancelled_seed_flags_only_the_next_leg(self):
        s = seed(cancelled=True, cancel_code="B", downstream=[down(1, 50), down(2, 50)])
        flags = live.knock_on(s, {}, 0, FLAT)
        self.assertEqual([(f["leg_id"], f["reason"], f["carried_min"]) for f in flags],
                         [("L1", "inbound cancelled", None)])
        self.assertIn("cancelled (B) -> X1 AAA→BBB sched 21:00Z inbound cancelled", live.alert_text(s, flags, 0)
                      .replace("XX1", "X1"))

    @unittest.skipUnless(DEMO.exists(), "bundles/demo.rl missing")
    def test_rule_equals_the_graphs_passed_minutes(self):
        db = graph.open_store(DEMO)
        try:
            path = graph.path_of(db, "2026-09-21:OH:5376:DCA")
        finally:
            db.close()
        graph.attribute(path)
        for below, up in zip(path, path[1:]):
            s = seed(leg_id=up["leg_id"], arr_delay=up["arr_delay"], downstream=[{
                "hops": 1, "leg_id": below["leg_id"], "carrier": below["carrier"], "flight": below["flight"],
                "origin": below["origin"], "dest": below["dest"], "sched_dep_utc": below["sched_dep_utc"],
                "gap_min": up["turn_gap_min"], "dep_delay": None, "cancelled": False}])
            flags = live.knock_on(s, {}, 0)
            self.assertEqual(flags[0]["carried_min"] if flags else 0, up["passed_min"], up["leg_id"])


class BlankingAndEvents(unittest.TestCase):
    LEG = {"id": "2026-09-21:XX:1:AAA", "sched_dep_utc": "2026-09-21T20:00:00", "sched_arr_utc": "2026-09-21T22:00:00",
           "dep_utc": "2026-09-21T20:30:00", "dep_delay": 30, "arr_utc": "2026-09-21T22:40:00", "arr_delay": 40,
           "cancelled": False, "cancel_code": None, "diverted": False, "late_aircraft_min": 0, "carrier_min": 40,
           "weather_min": 0, "nas_min": 0, "security_min": 0}

    def test_blanking_hides_arrival_and_cancellation_after_the_start(self):
        k = live.known_at(self.LEG, "2026-09-21T21:00:00")
        self.assertEqual((k["dep_delay"], k["arr_delay"], k["arr_utc"], k["carrier_min"]), (30, None, None, None))
        cx = {**self.LEG, "dep_utc": None, "dep_delay": None, "arr_utc": None, "arr_delay": None, "cancelled": True,
              "cancel_code": "B"}
        self.assertEqual(live.known_at(cx, "2026-09-21T19:59:00")["cancelled"], False)
        self.assertEqual(live.known_at(cx, "2026-09-21T20:00:00")["cancelled"], True)
        dv = {**self.LEG, "arr_utc": None, "arr_delay": None, "diverted": True}
        self.assertEqual(live.known_at(dv, "2026-09-21T21:59:00")["diverted"], False)
        self.assertEqual(len(live.blank_rows([self.LEG, dv], "2026-09-21T23:00:00")), 1)  # only the diversion's hidden

    def test_events_in_time_order(self):
        cx = {**self.LEG, "id": "2026-09-21:XX:2:AAA", "sched_dep_utc": "2026-09-21T20:30:00", "dep_utc": None,
              "dep_delay": None, "arr_utc": None, "arr_delay": None, "cancelled": True, "cancel_code": "A"}
        ev = live.replay_events([cx, self.LEG], "2026-09-21T20:00:00", "2026-09-21T23:00:00")
        self.assertEqual([(live._iso(t)[11:16], k) for t, k, _ in ev], [("20:30", "dep"), ("20:30", "cancel"),
                                                                         ("22:40", "arr")])
        self.assertEqual(ev[2][2]["carrier_min"], 40)
        self.assertEqual(live.replay_events([self.LEG], "2026-09-21T20:31:00", "2026-09-21T22:39:00"), [])

    def test_steps_end_with_done(self):
        st = list(live.steps("2026-09-21T21:00:00", "2026-09-21T22:30:00", 5))
        self.assertEqual(len(st), 19)
        self.assertEqual([s[4] for s in st].count(True), 1)
        self.assertEqual(live._iso(st[-1][3]), "2026-09-21T22:30:00")


class Scoring(unittest.TestCase):
    def test_score(self):
        truth = {"a": {"date": DAY, "dep_delay": 30, "cancelled": False},
                 "b": {"date": DAY, "dep_delay": 0, "cancelled": False},
                 "c": {"date": DAY, "dep_delay": None, "cancelled": True},
                 "z": {"date": "2026-09-22", "dep_delay": 0, "cancelled": False}}
        flagged = {"a": {"leg_id": "a", "reason": "late inbound", "carried_min": 20, "lead_min": 30},
                   "b": {"leg_id": "b", "reason": "late inbound", "carried_min": 20, "lead_min": -10}}
        s = live.score([{}], flagged, truth, DAY)
        self.assertEqual(s["base_rate"]["share"], 0.6667)
        li = s["late_inbound"]
        self.assertEqual((li["legs"], li["share"], li["median_lead_min"], li["overdue"]), (2, 0.5, 30, 1))
        self.assertEqual(li["median_error_min"], -5)

    def test_guard_copy_refuses_committed_stores(self):
        for bad in ("bundles/demo.rl", "bundles/live", "stores/days/x", "stores/live/x.rl", "tailchain"):
            with self.assertRaises(SystemExit, msg=bad):
                live.guard_copy(ROOT / bad)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(live.guard_copy(Path(d) / "run"), (Path(d) / "run").resolve())


@unittest.skipUnless(DEMO.exists(), "bundles/demo.rl missing")
class DemoNumbers(unittest.TestCase):
    """The acceptance numbers of 15 §6 from the in-memory replay (the watcher's rule, one commit per poll)."""

    @classmethod
    def setUpClass(cls):
        cls.db = graph.open_store(DEMO)
        cls.legs, cls.links = live.load_day(cls.db, DAY)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_quick_run(self):
        start, end = "2026-09-21T21:00:00", "2026-09-21T22:30:00"
        self.assertEqual((len(live.blank_rows(self.legs, start)), len(live.replay_events(self.legs, start, end))),
                         (28048, 3516))
        r = live.simulate(self.legs, self.links, start, end)
        self.assertEqual((len(r["alerts"]), len(r["flagged"]), r["commits"]), (817, 1270, 20))
        self.assertIn(HERO, [a["text"] for a in r["alerts"]])

    def test_full_day_score(self):
        s, e = live.window(DAY)
        r = live.simulate(self.legs, self.links, s, e)
        sc = live.score(r["alerts"], r["flagged"], live.truth_rows(self.db), DAY)
        li, ic, br = sc["late_inbound"], sc["inbound_cancelled"], sc["base_rate"]
        self.assertEqual((sc["alerts"], sc["legs_flagged"]), (2339, 3938))
        self.assertEqual((li["legs"], f"{li['share']:.1%}", li["median_lead_min"], li["overdue"]),
                         (3729, "83.5%", 193, 214))
        self.assertEqual((ic["legs"], f"{ic['share']:.1%}"), (209, "75.6%"))
        self.assertEqual((br["right"], br["legs"]), (6749, 20119))

    def test_baseline(self):
        b = live.baseline(self.db, DAY, {"late_inbound": {"legs": 3729, "right": 3113, "share": 0.8348}})
        self.assertEqual(live.baseline_text(b, "results/live_baseline.json"),
                         "wrote results/live_baseline.json: after any late inbound 5807 legs, 56.9% right (43.8% of "
                         "those known ahead); the watch 3729 legs, 83.5%; base rate 33.5%")

    def test_knock_on_alerts_is_point_in_time(self):
        before = live.knock_on_alerts(self.db, DAY, "2026-09-21T21:25:00", "2026-09-21:OH:5376:DCA")
        self.assertEqual(before["matching"], 0)
        at = live.knock_on_alerts(self.db, DAY, "2026-09-21T21:30:00", "2026-09-21:OH:5376:DCA")
        self.assertEqual([a["text"] for a in at["alerts"]], [HERO])


@unittest.skipUnless(DEMO.exists() and (ROOT / "tools" / "relate").exists(), "tools/relate or bundles/demo.rl missing")
class LiveEndToEnd(unittest.TestCase):
    def test_writer_and_watch(self):
        with tempfile.TemporaryDirectory() as d:
            into = Path(d) / "run"
            w = subprocess.Popen([str(PY), "-m", "tailchain.cli", "replay", "--day", DAY, "--from-store", str(DEMO),
                                  "--into", str(into), "--start", "2026-09-21T21:00", "--end", "2026-09-21T22:30",
                                  "--step-min", "10", "--speed", "3000"], cwd=ROOT, env=ENV, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            r = subprocess.run([str(PY), "-m", "tailchain.cli", "watch", "--live", str(into), "--interval", "0.05",
                                "--duration", "90"], cwd=ROOT, env=ENV, text=True, capture_output=True, timeout=120)
            out, _ = w.communicate(timeout=60)
            self.assertEqual(w.returncode, 0, out)
            self.assertTrue(out.startswith(f"{into}: 28048 legs blanked at 2026-09-21T21:00:00; replaying 3516 events"))
            self.assertEqual(r.returncode, 0, r.stderr)
            last = r.stdout.splitlines()[-1]
            self.assertRegex(last, r"^\d+ alerts \(\d+ legs\) over 11 commits; write-to-visible lag median ")
            self.assertGreater(len(r.stdout.splitlines()), 100)
            db = graph.open_store(into)
            try:
                rep = graph.run(db, "live_status")[0]
                self.assertEqual((rep["seq"], rep["done"]), (10, True))
                leg = graph.run_text(db, "MATCH (l:Leg {id: '2026-09-21:OH:5626:RDU'}) RETURN l.dep_delay AS d, "
                                         "l.arr_delay AS a, l.seq AS s")[0]
                # left 21:28Z (commit 3: 21:20-21:30), landed 22:50Z (after the window, so still blank)
                self.assertEqual((leg["d"], leg["a"], leg["s"]), (206, None, 3))
            finally:
                db.close()

    def test_watch_after_a_finished_replay_pages_by_commit_and_keeps_results_untouched(self):
        committed = ROOT / "results" / "live_alert_quality.json"
        before = committed.read_bytes() if committed.exists() else None
        with tempfile.TemporaryDirectory() as d:
            into = Path(d) / "run"
            w = subprocess.run([str(PY), "-m", "tailchain.cli", "replay", "--day", DAY, "--from-store", str(DEMO),
                                "--into", str(into), "--start", "2026-09-21T21:00", "--end", "2026-09-21T22:30",
                                "--speed", "0"], cwd=ROOT, env=ENV, text=True, capture_output=True, timeout=120)
            self.assertEqual(w.returncode, 0, w.stderr)
            r = subprocess.run([str(PY), "-m", "tailchain.cli", "watch", "--live", str(into), "--interval", "0.05",
                                "--duration", "60", "--score"], cwd=ROOT, env=ENV, text=True, capture_output=True,
                               timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("OH5376 DCA→GRR sched 00:58Z +178 carried (3 h 28 min ahead)", r.stdout)
            self.assertRegex(r.stdout, r"\d+ alerts \(\d+ legs\) over 20 commits;")
            self.assertTrue((into / "alert_quality.json").exists())
        self.assertEqual(committed.read_bytes() if committed.exists() else None, before)

    def test_commit_time_is_the_commit_not_the_latest(self):
        st = {"seq": 19, "sim_until": "2026-09-21T22:30:00", "start": "2026-09-21T21:00:00",
              "end": "2026-09-21T22:30:00", "step_min": 30}
        m = graph._mins
        self.assertEqual(live.commit_time(st, 2), m("2026-09-21T22:00:00"))
        self.assertEqual(live.commit_time(st, 19), m("2026-09-21T22:30:00"))
        self.assertEqual(live.commit_time({**st, "step_min": None}, 2), m("2026-09-21T22:30:00"))


if __name__ == "__main__":
    unittest.main()
