#!/usr/bin/env bash
# The no-keys judge path: verify the signed Relate 1.6.0 pin, install relate-db into .venv, run three checks.
# Environment: PYTHON (interpreter used to make .venv, default python3), RELATE_WHEEL (a wheel you downloaded).
set -euo pipefail
cd "$(dirname "$0")"
START=$(date +%s)
PYTHON=${PYTHON:-python3}
BASE=https://github.com/relatedb/relate/releases/download/v1.6.0
trap 'rc=$?; if [ $rc -ne 0 ]; then echo "judge.sh: FAILED in $(( $(date +%s) - START ))s"; fi' EXIT

fail() { echo "FAIL: $*"; exit 1; }
sha() { shasum -a 256 "$1" | awk '{print $1}'; }

echo "== 1/3 verify the Relate 1.6.0 pin (signature, then hashes)"
command -v ssh-keygen >/dev/null || fail "ssh-keygen (OpenSSH 8.1+) is required to verify the signature"
ssh-keygen -Y verify -f vendor/allowed_signers -I relate-release -n relate-release \
  -s vendor/SHA256SUMS.sig < vendor/SHA256SUMS >/dev/null 2>&1 \
  || fail "vendor/SHA256SUMS signature does not verify"
echo "signature ok: vendor/SHA256SUMS (relate-release, ed25519)"

# assets.json is not an asset of itself: hash it directly and compare with its SHA256SUMS line.
want=$(awk '$2 == "assets.json" {print $1}' vendor/SHA256SUMS)
[ -n "$want" ] && [ "$(sha vendor/assets.json)" = "$want" ] \
  || fail "vendor/assets.json does not match vendor/SHA256SUMS"
echo "hashes ok: vendor/assets.json matches vendor/SHA256SUMS"

"$PYTHON" - <<'PY' || fail "requirements-judge.txt does not list exactly the 5 relate-db 1.6.0 wheels of vendor/assets.json"
import json, re, sys
assets = json.load(open("vendor/assets.json"))
wheels = {v["sha256"] for k, v in assets.items() if k.startswith("relate_db-1.6.0") and k.endswith(".whl")}
pinned = set(re.findall(r"--hash=sha256:([0-9a-f]{64})", open("requirements-judge.txt").read()))
sys.exit(0 if len(wheels) == 5 and wheels == pinned else 1)
PY
echo "pins ok: requirements-judge.txt lists the 5 relate-db 1.6.0 wheels of vendor/assets.json"

echo "== 2/3 install relate-db==1.6.0 into .venv"
[ -x .venv/bin/python ] || "$PYTHON" -m venv .venv
.venv/bin/python -m pip --version >/dev/null 2>&1 || .venv/bin/python -m ensurepip --upgrade >/dev/null 2>&1 || true
HAVE_PIP=1
.venv/bin/python -m pip --version >/dev/null 2>&1 || HAVE_PIP=0

asset_hash() { "$PYTHON" -c 'import json,sys;print(json.load(open("vendor/assets.json"))[sys.argv[1]]["sha256"])' "$1"; }
# Install a wheel file after checking its hash against vendor/assets.json by file name.
install_wheel() {
  local file=$1 name want got
  name=$(basename "$file"); want=$(asset_hash "$name") || return 1
  got=$(sha "$file")
  [ "$got" = "$want" ] || return 1
  if [ "$HAVE_PIP" = 1 ]; then
    .venv/bin/python -m pip install --quiet --no-deps --force-reinstall "$file" || return 1
  else
    command -v uv >/dev/null || return 1
    uv pip install --quiet --python .venv/bin/python --no-deps --reinstall "$file" || return 1
  fi
  INSTALLED_HASH=$got
}

if [ -n "${RELATE_WHEEL:-}" ]; then
  install_wheel "$RELATE_WHEEL" || fail "RELATE_WHEEL does not match vendor/assets.json (or could not be installed)"
  echo "installed from RELATE_WHEEL (hash verified against vendor/assets.json)"
elif [ "$HAVE_PIP" = 1 ] && .venv/bin/python -m pip install --quiet --require-hashes --only-binary=:all: -r requirements-judge.txt >/dev/null 2>&1; then
  echo "installed from PyPI (hash-pinned)"
else
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64)  WHEEL=relate_db-1.6.0-cp39-abi3-macosx_11_0_arm64.whl ;;
    Darwin-x86_64) WHEEL=relate_db-1.6.0-cp39-abi3-macosx_10_12_x86_64.whl ;;
    Linux-x86_64)  WHEEL=relate_db-1.6.0-cp39-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl ;;
    Linux-aarch64|Linux-arm64) WHEEL=relate_db-1.6.0-cp39-abi3-manylinux2014_aarch64.manylinux_2_17_aarch64.whl ;;
    *) WHEEL="" ;;
  esac
  mkdir -p .venv/wheels
  if [ -n "$WHEEL" ] \
     && { curl -fsSL --retry 2 -o ".venv/wheels/$WHEEL" "$BASE/$WHEEL" || { rm -f ".venv/wheels/$WHEEL"; false; }; } \
     && { install_wheel ".venv/wheels/$WHEEL" || { rm -f ".venv/wheels/$WHEEL"; false; }; }; then
    echo "installed from the GitHub release: sha256 $INSTALLED_HASH, the one vendor/assets.json lists"
  else
    echo "FAIL: relate-db==1.6.0 could not be installed from PyPI or from the GitHub release (no network?)."
    echo "Offline: curl -fLO $BASE/<wheel for your platform, see vendor/assets.json>"
    echo "         RELATE_WHEEL=./<wheel> ./judge.sh"
    echo "CLI:     curl -fLO $BASE/<relate-darwin-arm64|relate-linux-amd64|...>"
    echo "         grep ' <cli>\$' vendor/SHA256SUMS | shasum -a 256 -c -"
    exit 1
  fi
fi
.venv/bin/python -c 'import relate, sys; sys.exit(0 if relate.__version__ == "1.6.0" else 1)' \
  || fail "relate 1.6.0 could not be imported from .venv"
echo "relate binding imported"
# The Relate CLI (signed release, hash-checked against vendor/SHA256SUMS) gives Relate's own MCP server and Bolt on the
# same file (demo/mcp.json) and `relate clone`. Optional for the three checks below; a failed download is only a note.
if [ ! -x tools/relate ]; then
  scripts/get-relate-cli.sh >/dev/null 2>&1 || echo "note: Relate CLI not installed (run scripts/get-relate-cli.sh); the checks below do not need it"
fi
[ -x tools/relate ] && echo "relate CLI: $(RELATE_TELEMETRY=off tools/relate --version 2>/dev/null | head -1) (tools/relate)"

echo "== 3/3 the judge's three checks (committed demo bundle, no month stores)"
RC=0
check() { # label, expected, needle, args...
  local label=$1 expected=$2 needle=$3; shift 3
  local out rc=0 n
  echo "-- $label"
  echo "\$ tailchain $*"
  out=$(PYTHONPATH="$PWD" .venv/bin/python -m tailchain.cli "$@" 2>&1) || rc=$?
  n=$(printf '%s\n' "$out" | wc -l | tr -d ' ')
  printf '%s\n' "$out" | head -4 | sed 's/^/  | /'
  if [ "$n" -gt 4 ]; then echo "  | ... ($n lines in total)"; fi
  echo "  expected: $expected"
  if [ "$rc" -eq 0 ] && printf '%s\n' "$out" | grep -qF -- "$needle"; then
    echo "  PASS"
  else
    echo "  FAIL (exit $rc)"; RC=1
  fi
}
check "(a) why: the hero flight traced back to its root" \
  "the output contains '[root: NAS delay at RDU]'" "[root: NAS delay at RDU]" \
  why OH5376 --date 2026-09-21
check "(b) blast: PHL departures cancelled 14:00-18:00 UTC on 2026-09-21" \
  "the output contains 'PHL within 300 km: 20 airports; 85 departures cancelled'" \
  "PHL within 300 km: 20 airports; 85 departures cancelled" \
  blast --airport PHL --from 2026-09-21T14:00:00 --to 2026-09-21T18:00:00
check "(c) why: same official reason (late aircraft), the opposite answer" \
  "the output contains '[root: carrier delay at TPA]'" "[root: carrier delay at TPA]" \
  why DL1018 --date 2026-09-20

if [ "$RC" -eq 0 ]; then
  echo "judge.sh: all checks PASS in $(( $(date +%s) - START ))s"
else
  exit 1
fi
