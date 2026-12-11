"""python -m generic why|blast <job id> --store S [--json] [--as-of ISO]; python -m generic cascade --store S"""
import argparse
import json
import sys

from . import engine


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m generic")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("why", "blast"):
        p = sub.add_parser(name)
        p.add_argument("id")
        p.add_argument("--store", required=True)
        p.add_argument("--json", action="store_true")
        if name == "why":
            p.add_argument("--as-of")
    p = sub.add_parser("cascade")
    p.add_argument("--store", required=True)
    p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    db = engine.connect(a.store)
    try:
        if a.cmd == "why":
            res = engine.why(db, a.id, a.as_of)
            ok = res.get("found", True) is not False and res.get("label") is not None
            text = engine.format_why(res)
        elif a.cmd == "blast":
            res = engine.blast(db, a.id)
            ok = res is not None
            text = engine.format_blast(res, a.id)
        else:
            res = engine.cascade(db)
            ok, text = True, engine.format_cascade(res)
        print(json.dumps(res, indent=2, default=str) if a.json else text)
        return 0 if ok else 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
