"""The subcommands after `why` (replicate/07 §1): blast, origins, worst-root, precedents, mcp."""
from __future__ import annotations

import json
import sys

from tailchain import graph


def _store(args, date=None):
    from tailchain.cli import resolve_store
    return graph.open_store(resolve_store(args.store, date))


def _emit(args, payload, text):
    print(json.dumps(payload, indent=2, default=str) if args.json else text)
    return 0


def cmd_blast(args):
    from tailchain import blast
    db = _store(args, args.frm)
    graph.require_date(db, args.frm[:10])
    r = blast.blast(db, args.airport, args.frm, args.to, args.radius_km, as_of=args.as_of)
    if not r["found"]:
        print(f"error: {r['error']}", file=sys.stderr)
        return 1
    return _emit(args, r, blast.blast_text(r))


def cmd_origins(args):
    from tailchain import origins
    db = _store(args, args.date)
    r = origins.origins_at(db, args.airport, args.date)
    return _emit(args, r, origins.origins_text(r))


def cmd_worst(args):
    from tailchain import origins
    if not args.airports and not args.centre:
        raise SystemExit("worst-root: pass --airports A,B or --centre IATA")
    db = _store(args, args.date)
    airports = [a for a in args.airports.split(",") if a] if args.airports else None
    r = origins.worst_root(db, args.date, airports=airports, centre=args.centre, radius_km=args.radius_km)
    return _emit(args, r, origins.worst_text(r))


def cmd_precedents(args):
    from tailchain import mcp
    date = args.date or (args.leg[:10] if graph.LEG_RE.match(args.leg) else None)
    db = _store(args, date)
    a = {"leg_id": args.leg} if graph.LEG_RE.match(args.leg) else {"flight": args.leg, "date": args.date}
    try:
        r = mcp._precedents(db, {**a, "limit": args.limit})
    except mcp.ToolError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return _emit(args, r, r["summary"])


def cmd_mcp(args):
    from tailchain import mcp, memory
    mem = str(memory.check_dir(args.memory)) if args.memory else None
    return mcp.serve(store=args.store, memory=mem)


def register(sub, common):
    b = common(sub.add_parser("blast", help="cancelled departures near an airport and their downstream legs"))
    b.add_argument("--airport", required=True)
    b.add_argument("--from", dest="frm", required=True)
    b.add_argument("--to", required=True)
    b.add_argument("--radius-km", type=float, default=300)
    b.set_defaults(fn=cmd_blast)

    o = common(sub.add_parser("origins", help="where an airport-day's late-aircraft minutes started"))
    o.add_argument("--airport", required=True)
    o.add_argument("--date", required=True)
    o.set_defaults(fn=cmd_origins)

    w = common(sub.add_parser("worst-root", help="the root leg explaining the most late-aircraft minutes in a region"))
    w.add_argument("--airports")
    w.add_argument("--centre")
    w.add_argument("--radius-km", type=float, default=300)
    w.add_argument("--date", required=True)
    w.set_defaults(fn=cmd_worst)

    p = common(sub.add_parser("precedents", help="earlier Decisions that share this leg's root, advisory or aircraft"))
    p.add_argument("leg")
    p.add_argument("--date")
    p.add_argument("--limit", type=int, default=5)
    p.set_defaults(fn=cmd_precedents)

    m = common(sub.add_parser("mcp", help="the MCP server on stdio"))
    m.add_argument("--memory")
    m.set_defaults(fn=cmd_mcp)
