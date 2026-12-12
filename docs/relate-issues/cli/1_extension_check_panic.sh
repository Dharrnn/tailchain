#!/usr/bin/env bash
# Item 1: relate extension check with relative paths.
R="$(cd "$(dirname "$0")/../../.." && pwd)/tools/relate"
S=${TMPDIR:-/tmp}/relate-repro/cli; mkdir -p $S/ext; cd $S/ext
$R --version
for a in . ./ .. "$S/ext"; do
  echo "== relate extension check $a"; RUST_BACKTRACE=1 $R extension check "$a" 2>&1 | head -25; echo "exit=${PIPESTATUS[0]}"
done
