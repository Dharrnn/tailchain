#!/usr/bin/env bash
# Download this platform's signed Relate 1.6.0 CLI into tools/relate.
# The SHA-256 is checked against vendor/SHA256SUMS (itself signature-verified by judge.sh)
# before the file is made executable. A bad or truncated download is deleted; exit 1.
# RELATE_CLI=<path> installs a file you downloaded yourself (hash-checked first).
set -euo pipefail
cd "$(dirname "$0")/.."

BASE=https://github.com/relatedb/relate/releases/download/v1.6.0
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64)            CLI=relate-darwin-arm64 ;;
  Darwin-x86_64)           CLI=relate-darwin-amd64 ;;
  Linux-x86_64)            CLI=relate-linux-amd64 ;;
  Linux-aarch64|Linux-arm64) CLI=relate-linux-arm64 ;;
  *) echo "FAIL: no Relate 1.6.0 CLI for $(uname -s)-$(uname -m)" >&2; exit 1 ;;
esac

want=$(awk -v f="$CLI" '$2 == f {print $1}' vendor/SHA256SUMS)
[ -n "$want" ] || { echo "FAIL: $CLI is not listed in vendor/SHA256SUMS" >&2; exit 1; }

mkdir -p tools
tmp=tools/.relate.download
rm -f "$tmp"
if [ -n "${RELATE_CLI:-}" ]; then
  cp "$RELATE_CLI" "$tmp"
else
  curl -fsSL --retry 2 -o "$tmp" "$BASE/$CLI" || { rm -f "$tmp"; echo "FAIL: download of $CLI failed" >&2; exit 1; }
fi
got=$(shasum -a 256 "$tmp" | awk '{print $1}')
if [ "$got" != "$want" ]; then
  rm -f "$tmp"
  echo "FAIL: $CLI sha256 $got does not match vendor/SHA256SUMS ($want); file deleted" >&2
  exit 1
fi
mv -f "$tmp" tools/relate
chmod +x tools/relate
echo "installed tools/relate ($CLI, sha256 $got)"
