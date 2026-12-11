"""data/sources.lock.json and tailchain/data.py (replicate/_raw/02-data.md section 1-3). No network."""
import hashlib
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from tailchain import data

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "data" / "sources.lock.json"
ENTRY_KEYS = {"url", "file", "bytes", "sha256", "fetched", "licence"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


class LockFile(unittest.TestCase):
    def setUp(self):
        self.text = LOCK.read_text(encoding="utf-8")
        self.lock = json.loads(self.text)

    def test_shape_and_serialisation(self):
        self.assertEqual(self.lock["schema"], 1)
        self.assertEqual(len(self.lock["sources"]), 41)
        self.assertEqual(self.text, json.dumps(self.lock, indent=2, sort_keys=True) + "\n")
        for key, e in self.lock["sources"].items():
            self.assertEqual(set(e), ENTRY_KEYS, key)

    def test_keys_are_exactly_the_nine_month_fetch_set(self):
        months = data.parse_months("2026-01..2026-09")
        self.assertEqual(set(data.keys_for(months)), set(self.lock["sources"]))

    def test_known_values_from_the_spec_table(self):
        s = self.lock["sources"]
        self.assertEqual(s["bts-2026-09"]["sha256"], "df860a15cf6fa004db86f9449bd17650492b10f0e3854a55acfcb517186f87b0")
        self.assertEqual(s["bts-2026-09"]["bytes"], 28110802)
        self.assertEqual(s["faa-releasable-aircraft"]["bytes"], 73287764)
        self.assertEqual(s["bts-mkt-2026-01"]["file"], "data/raw/mkt/2026-01.zip")
        self.assertTrue(s["bts-2026-03"]["url"].endswith("_2026_3.zip"))
        self.assertEqual(s["bts-2026-03"]["fetched"], "2026-12-07")
        self.assertEqual(s["bts-mkt-2026-03"]["fetched"], "2026-12-09")
        self.assertIn("public domain, 17 U.S.C. 105", s["bts-2026-01"]["licence"])

    def test_every_hash_is_hex_and_the_two_flagged_ones_are_visible(self):
        bad = {k for k, e in self.lock["sources"].items() if len(e["sha256"]) != 64}
        self.assertEqual(bad, {"iem-asos-2026-01"})  # the spec prints this hash with 63 digits and a [?] mark
        for k, e in self.lock["sources"].items():
            int(e["sha256"], 16)

    def test_month_spec_totals(self):
        spec = json.loads((ROOT / "data" / "month_spec.json").read_text())
        ms = spec["months"].values()
        self.assertEqual(sum(m["legs"] for m in ms), 5298995)
        self.assertEqual(sum(m["cancelled"] for m in ms), 108788)
        self.assertEqual(sum(m["diverted"] for m in ms), 17752)
        self.assertEqual(spec["totals"]["flown"], 5172455)

    def test_parse_months(self):
        self.assertEqual(data.parse_months("2026-11..2027-02"), ["2026-11", "2026-12", "2027-01", "2027-02"])
        self.assertEqual(data.parse_months("2026-01,2026-03"), ["2026-01", "2026-03"])


class Fetch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.lock_path = self.root / "lock.json"
        self.addCleanup(self.tmp.cleanup)

    def pin(self, keys_to_bytes):
        sources = {}
        for key, (rel, body) in keys_to_bytes.items():
            sources[key] = {"url": f"https://example.invalid/{key}", "file": rel, "bytes": len(body), "sha256": sha(body),
                            "fetched": "2026-12-07", "licence": "x"}
        data.save_lock({"schema": 1, "sources": sources}, self.lock_path)
        return sources

    def run_fetch(self, months="2026-09", **kw):
        return data.fetch(months, lock_path=self.lock_path, root=self.root, log=lambda *_: None,
                          sleep=lambda _s: None, **kw)

    def full_set(self, body=b"x"):
        files = {k: (f"data/raw/{k}.bin", body) for k in data.keys_for(["2026-09"])}
        return files

    def test_missing_files_are_downloaded_and_verified(self):
        files = {k: v for k, v in self.full_set().items() if not k.startswith(("faa-", "iem-"))}
        self.pin({**files, **{k: v for k, v in self.full_set().items() if k.startswith(("faa-", "iem-"))}})
        got = []

        def fake(url, dest, log=None, sleep=None):
            got.append(url)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"x")
        res = self.run_fetch(downloader=fake)
        self.assertEqual(res["bts-2026-09"], "ok")
        self.assertTrue(res["faa-adv-2026-09"].startswith("skipped"))
        self.assertTrue(res["iem-asos-2026-09"].startswith("skipped"))
        self.assertTrue(res["faa-releasable-aircraft"].startswith("skipped"))
        self.assertNotIn("https://example.invalid/faa-releasable-aircraft", got)
        self.assertEqual(len(got), 6)  # bts, mkt, carriers, ourairports, mwgg, nasr

    def test_changed_file_is_refused_with_the_spec_message(self):
        files = self.full_set()
        self.pin(files)
        for k, (rel, _) in files.items():
            if k.startswith(("bts-", "bts-mkt", "ourairports", "mwgg", "faa-nasr")):
                (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
                (self.root / rel).write_bytes(b"x")
        (self.root / files["bts-2026-09"][0]).write_bytes(b"changed")
        with self.assertRaises(data.IntegrityError) as cm:
            self.run_fetch()
        msg = str(cm.exception)
        self.assertEqual(msg, f"bts-2026-09: sha256 {sha(b'changed')} / 7 bytes does not match the lock "
                              f"({sha(b'x')} / 1); delete {self.root / files['bts-2026-09'][0]} and re-fetch")
        self.assertIn("does not match the lock", msg)
        self.assertTrue((self.root / files["bts-2026-09"][0]).exists())  # never silently replaced

    def test_update_lock_repins_with_todays_date(self):
        files = self.full_set()
        self.pin(files)
        for k, (rel, _) in files.items():
            if k.startswith(("bts-", "ourairports", "mwgg", "faa-nasr")):
                (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
                (self.root / rel).write_bytes(b"x")
        (self.root / files["bts-2026-09"][0]).write_bytes(b"changed")
        res = self.run_fetch(update_lock=True)
        self.assertEqual(res["bts-2026-09"], "pinned")
        e = data.load_lock(self.lock_path)["sources"]["bts-2026-09"]
        self.assertEqual((e["sha256"], e["bytes"]), (sha(b"changed"), 7))
        self.assertNotEqual(e["fetched"], "2026-12-07")

    def test_unpinned_key_message(self):
        data.save_lock({"schema": 1, "sources": {}}, self.lock_path)
        with self.assertRaises(data.IntegrityError) as cm:
            self.run_fetch()
        self.assertEqual(str(cm.exception), "bts-2026-09 is not in sources.lock.json; "
                                            "run fetch(..., update_lock=True) to pin it")

    def test_manual_key_message_and_registry_only_when_present(self):
        e = self.pin({"faa-releasable-aircraft": ("data/raw/ref/ReleasableAircraft.zip", b"r")})["faa-releasable-aircraft"]
        self.assertEqual(data.manual_message("faa-releasable-aircraft", e),
                         "faa-releasable-aircraft: download https://example.invalid/faa-releasable-aircraft by hand in a "
                         "browser to data/raw/ref/ReleasableAircraft.zip (scripted downloads are refused)")
        self.assertIn("faa-releasable-aircraft", data.MANUAL)

    def test_check_file_states(self):
        e = self.pin({"k": ("a/k.bin", b"abc")})["k"]
        self.assertEqual(data.check_file("k", e, self.root), "missing")
        (self.root / "a").mkdir()
        (self.root / "a/k.bin").write_bytes(b"abc")
        self.assertEqual(data.check_file("k", e, self.root), "ok")
        (self.root / "a/k.bin").write_bytes(b"abd")
        self.assertIn("does not match the lock", data.check_file("k", e, self.root))

    def test_lock_is_saved_atomically_sorted(self):
        data.save_lock({"schema": 1, "sources": {"b": {}, "a": {}}}, self.lock_path)
        self.assertEqual(self.lock_path.read_text(), json.dumps({"schema": 1, "sources": {"a": {}, "b": {}}}, indent=2) + "\n")
        self.assertFalse(self.lock_path.with_suffix(".json.tmp").exists())


class Download(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dest = Path(self.tmp.name) / "d" / "f.bin"
        self.addCleanup(self.tmp.cleanup)

    class Resp:
        def __init__(self, body):
            self.body, self.i = body, 0

        def read(self, n):
            c = self.body[self.i:self.i + n]
            self.i += n
            return c

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def test_streams_via_part_file_with_user_agent(self):
        seen = {}

        def opener(req, timeout):
            seen["ua"], seen["timeout"] = req.get_header("User-agent"), timeout
            return self.Resp(b"hello")
        with mock.patch("urllib.request.urlopen", opener):
            data.download("https://example.invalid/x", self.dest, log=lambda *_: None)
        self.assertEqual(self.dest.read_bytes(), b"hello")
        self.assertEqual(seen, {"ua": "tailchain-data-builder/0.1", "timeout": 600})
        self.assertFalse(self.dest.with_name("f.bin.part").exists())

    def test_cap_refuses_and_removes_part(self):
        with mock.patch("urllib.request.urlopen", lambda req, timeout: self.Resp(b"x" * 100)), \
                mock.patch.object(data, "MAX_DOWNLOAD", 10):
            with self.assertRaises(data.IntegrityError):
                data.download("https://example.invalid/x", self.dest, log=lambda *_: None)
        self.assertFalse(self.dest.exists())
        self.assertFalse(self.dest.with_name("f.bin.part").exists())

    def test_429_and_503_retry_with_growing_sleep_then_give_up(self):
        calls, sleeps = [], []

        def opener(req, timeout):
            calls.append(1)
            raise urllib.error.HTTPError(req.full_url, 429 if len(calls) % 2 else 503, "busy", {}, None)
        with mock.patch("urllib.request.urlopen", opener):
            with self.assertRaises(urllib.error.HTTPError):
                data.download("https://example.invalid/x", self.dest, log=lambda *_: None, sleep=sleeps.append)
        self.assertEqual(len(calls), 4)
        self.assertEqual(sleeps, [30, 60, 90])

    def test_other_http_errors_are_not_retried(self):
        calls = []

        def opener(req, timeout):
            calls.append(1)
            raise urllib.error.HTTPError(req.full_url, 404, "gone", {}, None)
        with mock.patch("urllib.request.urlopen", opener):
            with self.assertRaises(urllib.error.HTTPError):
                data.download("https://example.invalid/x", self.dest, log=lambda *_: None, sleep=lambda s: None)
        self.assertEqual(len(calls), 1)


class RealFilesAgainstTheLock(unittest.TestCase):
    """Whatever raw files are present are checked for real; absent ones are skipped, not failed."""

    def test_present_reporting_zips_match_the_spec_hashes(self):
        lock = data.load_lock()["sources"]
        checked = 0
        for k, e in lock.items():
            if k.startswith("bts-20") and (ROOT / e["file"]).exists():
                self.assertEqual(data.check_file(k, e), "ok", k)
                checked += 1
        if not checked:
            self.skipTest("no BTS zips downloaded")


if __name__ == "__main__":
    unittest.main()
