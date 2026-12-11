#!/bin/sh
# ./tailchain.sh <command> ...  runs the TailChain CLI from this checkout (after ./judge.sh has made .venv).
here=$(cd "$(dirname "$0")" && pwd)
PYTHONPATH="$here${PYTHONPATH:+:$PYTHONPATH}" exec "$here/.venv/bin/python" -m tailchain.cli "$@"
