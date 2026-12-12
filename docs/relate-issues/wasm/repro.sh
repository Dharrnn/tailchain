#!/usr/bin/env bash
# Copies the vendored Relate 1.6.0 WASM bundle and the repo's write() guard next to the repro page in a temp dir,
# serves it on localhost and runs run.mjs (headless Chromium via Playwright), then stops the server.
# Usage: PLAYWRIGHT_NODE_MODULES=<a node_modules dir holding playwright> ./repro.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
WORK="$(mktemp -d)"
SRV=""
cleanup() { [ -n "$SRV" ] && kill "$SRV" 2>/dev/null; rm -r "$WORK"; }
trap cleanup EXIT
cp -R "$REPO"/web/vendor/relate-wasm/{relate.js,relate_bg.wasm,opfs.js,trap.js,snippets} "$WORK/"
cp "$REPO/web/lib/opfs-store.mjs" "$HERE"/{index.html,worker.js,run.mjs} "$WORK/"
ln -s "${PLAYWRIGHT_NODE_MODULES:?set it to a node_modules dir holding playwright}" "$WORK/node_modules"
PORT="$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')"
(cd "$WORK" && exec python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1) &
SRV=$!
sleep 1
(cd "$WORK" && node run.mjs "$PORT")
