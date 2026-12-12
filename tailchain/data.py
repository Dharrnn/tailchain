"""`tailchain fetch`: every raw source, downloaded politely and pinned by SHA-256 + bytes (design notes 02-data.md §1-§3).

`data/sources.lock.json` is `{"schema": 1, "sources": {key: {url, file, bytes, sha256, fetched, licence}}}`.
`fetch(months)` ensures each key's file exists and equals its lock entry; any difference is an IntegrityError, never a
silent update (`update_lock=True` is the only way to re-pin).

Built here: BTS reporting and marketing zips, the BTS carrier lookup, OurAirports, mwgg, the FAA NASR zip, the manual
registry (verified only if present), and verification of an FAA advisory month that already has a MANIFEST.tsv.
Not built (reported "skipped", never faked): the FAA ATCSCC crawl, and IEM weather unless `weather=True`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "data" / "sources.lock.json"
USER_AGENT = "tailchain-data-builder/0.1"
MAX_DOWNLOAD = 200 << 20
TIMEOUT_S = 600
CHUNK = 1 << 20
RETRIES = 4
MANUAL = {"faa-releasable-aircraft"}


class IntegrityError(Exception):
    """A raw file is missing, unpinned, or differs from the lock."""


# ---------------------------------------------------------------- lock file

def load_lock(path: Path = LOCK) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else {"schema": 1, "sources": {}}


def save_lock(lock: dict, path: Path = LOCK) -> None:
    """Sorted, indent 2, trailing newline; written to .json.tmp then os.replace (02 §1)."""
    path = Path(path)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def parse_months(spec: str) -> list[str]:
    """'2026-01..2026-09' or '2026-01,2026-03' -> ['2026-01', ...]."""
    if ".." in spec:
        a, b = spec.split("..", 1)
        (y, m), (y2, m2) = (map(int, a.split("-")), map(int, b.split("-")))
        out = []
        while (y, m) <= (y2, m2):
            out.append(f"{y:04d}-{m:02d}")
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        return out
    return [s.strip() for s in spec.split(",") if s.strip()]


def keys_for(months: list[str]) -> list[str]:
    """The keys `fetch` ensures, in the order of 02 §1 (the registry last, and only if present)."""
    ks: list[str] = []
    for m in months:
        ks += [f"bts-{m}", f"bts-mkt-{m}", f"iem-asos-{m}", f"faa-adv-{m}"]
    return ks + ["bts-unique-carriers", "ourairports-airports", "mwgg-airports-tz", "faa-nasr-apt",
                 "faa-releasable-aircraft"]


# ---------------------------------------------------------------- hashing and download

def sha256_file(path: Path) -> tuple[str, int]:
    h, n = hashlib.sha256(), 0
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
            n += len(chunk)
    return h.hexdigest(), n


def download(url: str, dest: Path, log=print, sleep=time.sleep) -> None:
    """Stream to <dest>.part (<= 200 MiB), then os.replace; 429/503 retried up to 4 tries, 30*(attempt+1) s."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    try:
        for attempt in range(RETRIES):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp, open(part, "wb") as out:
                    total = 0
                    while chunk := resp.read(CHUNK):
                        total += len(chunk)
                        if total > MAX_DOWNLOAD:
                            raise IntegrityError(f"{url}: refused, larger than {MAX_DOWNLOAD >> 20} MiB")
                        out.write(chunk)
                os.replace(part, dest)
                return
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and attempt < RETRIES - 1:
                    wait = 30 * (attempt + 1)
                    log(f"  HTTP {e.code} from {url}; retrying in {wait} s")
                    sleep(wait)
                    continue
                raise
    finally:
        part.unlink(missing_ok=True)


# ---------------------------------------------------------------- FAA manifests

def verify_faa_pages(month_dir: Path) -> int:
    """Every page listed in MANIFEST.tsv matches its bytes and hash, and no page is unlisted. Returns the count."""
    listed = {}
    for line in (month_dir / "MANIFEST.tsv").read_text(encoding="utf-8").splitlines():
        rel, size, digest = line.split("\t")
        listed[rel] = (int(size), digest)
    for rel, (size, digest) in listed.items():
        p = month_dir / rel
        if not p.exists():
            raise IntegrityError(f"{month_dir.name}: manifest lists {rel} but it is missing")
        if sha256_file(p) != (digest, size):
            raise IntegrityError(f"{month_dir.name}: {rel} does not match MANIFEST.tsv")
    for p in sorted(month_dir.rglob("*.html")):
        if str(p.relative_to(month_dir)) not in listed:
            raise IntegrityError(f"{month_dir.name}: {p.relative_to(month_dir)} is not in MANIFEST.tsv")
    return len(listed)


# ---------------------------------------------------------------- verify / fetch

def check_file(key: str, entry: dict, root: Path = ROOT) -> str:
    """'ok', 'missing', or the verbatim mismatch message (02 §1), without touching the file."""
    path = root / entry["file"]
    if not path.exists():
        return "missing"
    digest, size = sha256_file(path)
    if digest != entry["sha256"] or size != entry["bytes"]:
        return (f"{key}: sha256 {digest} / {size} bytes does not match the lock "
                f"({entry['sha256']} / {entry['bytes']}); delete {path} and re-fetch")
    return "ok"


def fetch(months, update_lock: bool = False, *, weather: bool = False, lock_path: Path = LOCK, root: Path = ROOT,
          log=print, sleep=time.sleep, downloader=download) -> dict[str, str]:
    """Ensure every raw file of `months` exists and matches the lock. Returns {key: 'ok'|'pinned'|'skipped: why'}.

    Raises IntegrityError at the first problem (a mismatch leaves the file in place, as the message says)."""
    months = parse_months(months) if isinstance(months, str) else list(months)
    lock = load_lock(lock_path)
    sources = lock["sources"]
    result: dict[str, str] = {}
    for key in keys_for(months):
        entry = sources.get(key)
        path = root / entry["file"] if entry else None
        if key.startswith("faa-adv-"):
            month_dir = root / "data" / "raw" / "faa" / key[8:]
            if not (month_dir / "MANIFEST.tsv").exists():
                result[key] = "skipped: FAA crawl not built, no MANIFEST.tsv"
                log(f"{key}: {result[key]}")
                continue
            verify_faa_pages(month_dir)
        elif key == "faa-releasable-aircraft" and (path is None or not path.exists()):
            result[key] = "skipped: manual download absent"
            continue
        elif key.startswith("iem-") and not weather and (path is None or not path.exists()):
            result[key] = "skipped: IEM weather is optional (pass weather=True)"
            continue
        elif path is None or not path.exists():
            if key in MANUAL:
                raise IntegrityError(manual_message(key, entry))
            if entry is None:
                raise IntegrityError(f"{key} is not in sources.lock.json; run fetch(..., update_lock=True) to pin it")
            if key.startswith("iem-"):
                sleep(5)
            log(f"{key}: downloading {entry['url']}")
            downloader(entry["url"], path, log=log, sleep=sleep)
        if path is None:
            raise IntegrityError(f"{key} is not in sources.lock.json; run fetch(..., update_lock=True) to pin it")
        digest, size = sha256_file(path)
        if update_lock:
            if entry is None or (digest, size) != (entry["sha256"], entry["bytes"]):
                sources[key] = {**(entry or {}), "bytes": size, "sha256": digest,
                                "fetched": dt.date.today().isoformat()}
                result[key] = "pinned"
                continue
        if entry is None:
            raise IntegrityError(f"{key} is not in sources.lock.json; run fetch(..., update_lock=True) to pin it")
        if digest != entry["sha256"] or size != entry["bytes"]:
            raise IntegrityError(f"{key}: sha256 {digest} / {size} bytes does not match the lock "
                                 f"({entry['sha256']} / {entry['bytes']}); delete {path} and re-fetch")
        result[key] = "ok"
    if update_lock:
        save_lock(lock, lock_path)
    return result


def manual_message(key: str, entry: dict) -> str:
    return (f"{key}: download {entry['url']} by hand in a browser to {entry['file']} "
            f"(scripted downloads are refused)")


def lock_report(months, root: Path = ROOT, lock_path: Path = LOCK) -> dict[str, str]:
    """Read-only truth table for the lock: {key: 'ok' | 'missing' | mismatch message} for every entry of `months`."""
    sources = load_lock(lock_path)["sources"]
    return {k: check_file(k, sources[k], root) if k in sources else "not pinned" for k in keys_for(parse_months(months)
            if isinstance(months, str) else list(months))}


def main_fetch(args) -> int:
    try:
        res = fetch(args.months, update_lock=args.update_lock, weather=args.weather)
    except IntegrityError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print("fetched " + ", ".join(parse_months(args.months)))
    skipped = {k: v for k, v in res.items() if v.startswith("skipped")}
    for k, v in skipped.items():
        print(f"  {k}: {v}")
    return 0
