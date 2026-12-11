"""tailchain/build.py: the pure rules of replicate/_raw/02-data.md section 4, 5 and 8 (no stores, no network)."""
import csv
import datetime as dt
import io
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path

from tailchain import build

TZ = {"PHL": "America/New_York", "MIA": "America/New_York", "ORD": "America/Chicago", "DEN": "America/Denver"}

BASE = {
    "FlightDate": "2026-03-08", "Origin": "PHL", "Dest": "ORD", "IATA_CODE_Reporting_Airline": "AA",
    "Flight_Number_Reporting_Airline": "1372.00", "Tail_Number": "N100AA", "CRSDepTime": "0130",
    "CRSElapsedTime": "120.00", "CRSArrTime": "0330", "DepTime": "0131", "DepDelay": "1.00", "ArrTime": "0331",
    "ArrDelay": "1.00", "Cancelled": "0.00", "Diverted": "0.00", "CancellationCode": "",
    "CarrierDelay": "", "WeatherDelay": "", "NASDelay": "", "SecurityDelay": "", "LateAircraftDelay": "",
}


def utc(s):
    return dt.datetime.strptime(s, build.ISO)


def parse(**over):
    stats = Counter()
    return build.parse_leg({**BASE, **over}, TZ, stats), stats


class TestClocks(unittest.TestCase):
    def test_spring_forward_new_york(self):
        day = dt.date(2026, 3, 8)
        self.assertEqual(build.local_to_utc(day, 90, "America/New_York"), utc("2026-03-08T06:30:00"))
        self.assertEqual(build.local_to_utc(day, 3 * 60 + 30, "America/New_York"), utc("2026-03-08T07:30:00"))

    def test_fall_back_takes_first_pass(self):
        # 01:30 on 2026-11-01 happens twice in New York; fold 0 is the EDT one (UTC-4).
        self.assertEqual(build.local_to_utc(dt.date(2026, 11, 1), 90, "America/New_York"),
                         utc("2026-11-01T05:30:00"))

    def test_hhmm(self):
        self.assertEqual(build._hhmm("2400"), 1440)
        self.assertEqual(build._hhmm("600.00"), 360)
        self.assertIsNone(build._hhmm(""))
        self.assertIsNone(build._hhmm(None))
        self.assertEqual(build._hhmm("0130"), 90)

    def test_nearest_clock_picks_neighbouring_day(self):
        # Scheduled 23:50 PHL, departs 00:10 the next local day: clock 10 must land on day+1.
        day = dt.date(2026, 9, 20)
        target = build.local_to_utc(day, 23 * 60 + 50, "America/New_York") + dt.timedelta(minutes=20)
        got = build.nearest_clock(day, 10, "America/New_York", target)
        self.assertEqual(got, build.local_to_utc(dt.date(2026, 9, 21), 10, "America/New_York"))


class TestParseLeg(unittest.TestCase):
    def test_base_row(self):
        leg, stats = parse()
        self.assertEqual(leg["id"], "2026-03-08:AA:1372:PHL")
        self.assertEqual(leg["flight"], "1372")
        self.assertEqual(leg["sched_dep_utc"], "2026-03-08T06:30:00")
        self.assertEqual(leg["sched_arr_utc"], "2026-03-08T08:30:00")
        self.assertEqual(leg["tail"], "N100AA")
        self.assertEqual((leg["dep_delay"], leg["arr_delay"]), (1, 1))
        self.assertFalse(leg["cancelled"] or leg["diverted"])
        self.assertEqual(sum(stats.values()), 0)  # no clock or delay mismatches

    def test_delayed_row_actual_times(self):
        leg, stats = parse(DepDelay="25.00", DepTime="0155", ArrDelay="10.00", ArrTime="0340")
        self.assertEqual(leg["dep_utc"], "2026-03-08T06:55:00")
        self.assertEqual(leg["arr_utc"], "2026-03-08T08:40:00")
        self.assertEqual(sum(stats.values()), 0)

    def test_cause_minutes_and_empty_tail(self):
        leg, _ = parse(Tail_Number="", CarrierDelay="12.00", NASDelay="3.00")
        self.assertIsNone(leg["tail"])
        self.assertEqual((leg["carrier_min"], leg["nas_min"], leg["weather_min"]), (12, 3, None))

    def test_cancelled_keeps_code_and_no_actuals(self):
        leg, _ = parse(Cancelled="1.00", CancellationCode="B", DepTime="", DepDelay="", ArrTime="", ArrDelay="")
        self.assertTrue(leg["cancelled"])
        self.assertEqual(leg["cancel_code"], "B")
        self.assertIsNone(leg["dep_utc"])
        self.assertIsNone(leg["arr_delay"])

    def test_diverted_has_no_arrival(self):
        leg, _ = parse(Diverted="1.00", ArrTime="", ArrDelay="")
        self.assertTrue(leg["diverted"])
        self.assertIsNone(leg["arr_utc"])
        self.assertIsNone(leg["arr_delay"])
        self.assertIsNotNone(leg["dep_utc"])

    def test_rejections_are_counted(self):
        for over, key in (({"Origin": "XXX"}, "unknown_airport_tz"),
                          ({"Flight_Number_Reporting_Airline": ""}, "no_carrier_or_flight"),
                          ({"FlightDate": "garbage"}, "bad_flight_date"),
                          ({"CRSElapsedTime": ""}, "no_schedule"),
                          ({"CRSDepTime": ""}, "no_schedule")):
            leg, stats = parse(**over)
            self.assertIsNone(leg, over)
            self.assertEqual(stats[key], 1, over)

    def test_arrival_clock_mismatch_is_counted_not_fatal(self):
        leg, stats = parse(CRSArrTime="0500")
        self.assertIsNotNone(leg)
        self.assertEqual(stats["sched_arr_clock_mismatch"], 1)

    def test_overnight_arrival_crosses_midnight(self):
        # Dep 23:30 PHL (EDT), 180 min block -> 21:30 DEN? use ORD: 23:30 EDT = 03:30Z, +180 = 06:30Z = 01:30 CDT next day.
        leg, stats = parse(FlightDate="2026-09-20", CRSDepTime="2330", CRSElapsedTime="180.00", CRSArrTime="0130",
                           DepTime="2345", DepDelay="15", ArrTime="0145", ArrDelay="15")
        self.assertEqual(leg["sched_dep_utc"], "2026-09-21T03:30:00")
        self.assertEqual(leg["arr_utc"], "2026-09-21T06:45:00")
        self.assertEqual(sum(stats.values()), 0)


def leg(id_, tail, origin, dest, dep, arr):
    return {"id": id_, "tail": tail, "origin": origin, "dest": dest, "sched_dep_utc": dep, "sched_arr_utc": arr}


class TestNextOnTail(unittest.TestCase):
    def pair(self, gap, dest="ORD", nxt_origin="ORD"):
        a = leg("a", "N1", "PHL", dest, "2026-09-20T10:00:00", "2026-09-20T12:00:00")
        dep = utc("2026-09-20T12:00:00") + dt.timedelta(minutes=gap)
        b = leg("b", "N1", nxt_origin, "DEN", dep.strftime(build.ISO), (dep + dt.timedelta(hours=2)).strftime(build.ISO))
        stats = Counter()
        return build.link_next_on_tail([b, a], stats), stats

    def test_gap_bounds_inclusive(self):
        for gap in (-30, 1440, 0, 45):
            links, stats = self.pair(gap)
            self.assertEqual(links, [("a", "b", gap)], gap)
            self.assertEqual(sum(stats.values()), 0)
        for gap in (-31, 1441):
            links, stats = self.pair(gap)
            self.assertEqual(links, [], gap)
            self.assertEqual(stats["gap_out_of_range"], 1)

    def test_station_mismatch_counted_once_and_wins(self):
        # fails both the station test and the gap range: counted only as station_mismatch
        links, stats = self.pair(5000, nxt_origin="MIA")
        self.assertEqual(links, [])
        self.assertEqual(dict(stats), {"station_mismatch": 1})

    def test_legs_without_tail_never_link_and_sort_is_per_tail(self):
        a = leg("a", None, "PHL", "ORD", "2026-09-20T10:00:00", "2026-09-20T12:00:00")
        b = leg("b", None, "ORD", "DEN", "2026-09-20T13:00:00", "2026-09-20T15:00:00")
        c = leg("c", "N2", "ORD", "DEN", "2026-09-20T13:00:00", "2026-09-20T15:00:00")
        self.assertEqual(build.link_next_on_tail([a, b, c]), [])

    def test_chain_of_three_links_consecutive_pairs_only(self):
        a = leg("a", "N1", "PHL", "ORD", "2026-09-20T10:00:00", "2026-09-20T12:00:00")
        b = leg("b", "N1", "ORD", "DEN", "2026-09-20T13:00:00", "2026-09-20T15:00:00")
        c = leg("c", "N1", "DEN", "ORD", "2026-09-20T16:00:00", "2026-09-20T18:00:00")
        self.assertEqual(build.link_next_on_tail([c, a, b]), [("a", "b", 60), ("b", "c", 60)])


def marketing_zip(rows):
    cols = ["FlightDate", "IATA_Code_Operating_Airline", "Flight_Number_Operating_Airline", "Origin", "Dest",
            "Marketing_Airline_Network", "Flight_Number_Marketing_Airline", "Tail_Number", "Duplicate"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, cols)
    w.writeheader()
    for r in rows:
        w.writerow({"Duplicate": "N", "Tail_Number": "N100AA", **r})
    d = tempfile.mkdtemp()
    p = Path(d) / "m.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("m.csv", buf.getvalue())
    return p


class TestMarketing(unittest.TestCase):
    ROW = {"FlightDate": "2026-09-20", "IATA_Code_Operating_Airline": "OO", "Flight_Number_Operating_Airline": "5042.00",
           "Origin": "ORD", "Dest": "DEN", "Marketing_Airline_Network": "UA", "Flight_Number_Marketing_Airline": "6001"}
    LEGS = {"2026-09-20:OO:5042:ORD": {"dest": "DEN", "tail": "N100AA"}}

    def load(self, rows):
        stats = Counter()
        return build.load_marketing(marketing_zip(rows), self.LEGS, stats=stats), stats

    def test_match(self):
        out, stats = self.load([self.ROW])
        self.assertEqual(out, {"2026-09-20:OO:5042:ORD": ("UA", 6001)})
        self.assertEqual(stats["matched"], 1)

    def test_skips_and_counters(self):
        out, stats = self.load([
            {**self.ROW, "Duplicate": "Y"},
            {**self.ROW, "Flight_Number_Marketing_Airline": ""},
            {**self.ROW, "Flight_Number_Operating_Airline": "9999"},
            {**self.ROW, "Dest": "ATL"},
        ])
        self.assertEqual(out, {})
        self.assertEqual((stats["duplicate_skipped"], stats["no_flight_number"], stats["no_leg"],
                          stats["dest_mismatch"]), (1, 1, 1, 1))

    def test_first_row_wins_and_tail_mismatch_still_used(self):
        out, stats = self.load([{**self.ROW, "Tail_Number": "N999XX"},
                                {**self.ROW, "Marketing_Airline_Network": "DL", "Flight_Number_Marketing_Airline": "1"}])
        self.assertEqual(out["2026-09-20:OO:5042:ORD"], ("UA", 6001))
        self.assertEqual((stats["tail_mismatch"], stats["second_row_for_leg"], stats["matched"]), (1, 1, 1))


def bank_leg(i, minute, origin="ORD", dest="DEN", date="2026-09-20", block=120):
    dep = dt.datetime(2026, 9, 20, 12) + dt.timedelta(minutes=minute)
    return {"id": f"L{i}", "origin": origin, "dest": dest, "date": date,
            "sched_dep_utc": dep.strftime(build.ISO), "sched_arr_utc": (dep + dt.timedelta(minutes=block)).strftime(build.ISO)}


class TestHubBanks(unittest.TestCase):
    def setUp(self):
        # 50 marketed departures per day on one date makes ORD a UA hub.
        self.legs = [bank_leg(i, m) for i, m in enumerate(list(range(0, 60, 2)) + [100] * 10 + list(range(300, 320)))]
        self.legs = self.legs[:30] + self.legs[30:]
        self.marketed = {l["id"]: ("UA", 1) for l in self.legs}

    def test_below_threshold_is_no_hub(self):
        self.assertEqual(build.hub_banks(self.legs, self.marketed, TZ)[0], [])

    def make_hub(self):
        # 60 departures: 30 spaced 2 min (span 58), 10 at +100 (gap 42 > 20 -> new wave), 20 at +300.. (new wave)
        legs = [bank_leg(i, m) for i, m in enumerate(list(range(0, 60, 2)) + [100] * 10 + list(range(300, 320)))]
        return legs, {l["id"]: ("UA", 1) for l in legs}

    def test_wave_rules_and_ids(self):
        legs, marketed = self.make_hub()
        banks, departs, _ = build.hub_banks(legs, marketed, TZ)
        self.assertEqual([b["id"] for b in banks], ["UA:ORD:2026-09-20:01", "UA:ORD:2026-09-20:02", "UA:ORD:2026-09-20:03"])
        self.assertEqual([b["departures"] for b in banks], [30, 10, 20])
        self.assertEqual(departs["L0"], "UA:ORD:2026-09-20:01")
        self.assertEqual(departs["L40"], "UA:ORD:2026-09-20:02")

    def test_wave_span_limit_splits_a_continuous_stream(self):
        # one departure every 10 min for 70 departures: gaps are fine but a wave spans at most 60 min
        legs = [bank_leg(i, i * 10) for i in range(70)]
        marketed = {l["id"]: ("UA", 1) for l in legs}
        banks, _, _ = build.hub_banks(legs, marketed, TZ)
        self.assertEqual(banks[0]["departures"], 7)  # minutes 0..60 inclusive
        self.assertEqual(banks[1]["departures"], 7)

    def test_arrival_feeds_first_bank_with_connection_window(self):
        legs, marketed = self.make_hub()
        banks, _, _ = build.hub_banks(legs, marketed, TZ)
        # inbound arrives at ORD (UA hub) and must have dep_last >= arr + 30 and dep_first <= arr + 150
        base = dt.datetime(2026, 9, 20, 12)

        def inbound(id_, arr_min):
            arr = base + dt.timedelta(minutes=arr_min)
            return {"id": id_, "origin": "DEN", "dest": "ORD", "date": "2026-09-20",
                    "sched_dep_utc": (arr - dt.timedelta(hours=2)).strftime(build.ISO), "sched_arr_utc": arr.strftime(build.ISO)}
        # bank 1: first 0, last 58.  arr=28 -> last 58 >= 58 -> bank 1 ; arr=29 -> 58 < 59 -> bank 2 (first 100 <= 29+150)
        a28, a29, a_far = inbound("in28", 28), inbound("in29", 29), inbound("far", -400)
        # arr=-400: bank 1 last 58 >= -370 but first 0 > -400+150 -> feeds none
        allpool = legs + [a28, a29, a_far]
        marketed.update({"in28": ("UA", 5), "in29": ("UA", 5), "far": ("UA", 5), "in_dl": ("DL", 5)})
        banks, _, arrives = build.hub_banks(allpool, marketed, TZ)
        self.assertEqual(arrives["in28"], "UA:ORD:2026-09-20:01")
        self.assertEqual(arrives["in29"], "UA:ORD:2026-09-20:02")
        self.assertNotIn("far", arrives)
        self.assertEqual(sum(b["arrivals"] for b in banks), 2)

    def test_unmarketed_leg_feeds_no_bank(self):
        legs, marketed = self.make_hub()
        arr = dt.datetime(2026, 9, 20, 12, 20)
        inb = {"id": "nomkt", "origin": "DEN", "dest": "ORD", "date": "2026-09-20", "sched_dep_utc": "2026-09-20T10:00:00",
               "sched_arr_utc": arr.strftime(build.ISO)}
        _, _, arrives = build.hub_banks(legs + [inb], marketed, TZ)
        self.assertNotIn("nomkt", arrives)


if __name__ == "__main__":
    unittest.main()
