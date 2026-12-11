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
    register_claim(sub, common)


def cmd_claim(args):
    """One flight's claim file: a private .rl holding a Trip, the Decision with its chain and citations, the queries
    behind it (SHA-256) and the US DOT commitment (replicate/03 §6, 11 §4)."""
    import hashlib
    from pathlib import Path

    import relate

    from tailchain import cli, decisions, memory

    leg = args.leg_id or args.flight
    if not leg:
        raise SystemExit("claim: pass --flight FL --date D, or --leg-id ID")
    date = args.date or (leg[:10] if graph.LEG_RE.match(leg) else None)
    db = _store(args, date)
    try:
        leg_id = graph.resolve_leg(db, leg, args.date, verb="claim")
    except graph.Ambiguous as e:
        print(str(e))
        return 2
    graph.require_date(db, leg_id[:10])
    why = cli.why_answer(db, leg_id, as_of=args.as_of)
    if not why["found"]:
        print(f"no leg {leg_id} in this store")
        return 1
    waits = graph.run(db, "root_waits", {"id": why["root"]["leg_id"]}) if why.get("root") else []
    by = "tailchain"
    flight = f"{why['path'][0]['carrier']}{why['path'][0]['flight']}"
    trip = f"claim-{flight}-{leg_id[:10]}"
    out = Path(args.out)
    memory.check_dir(out)  # never write over a public store (bundles/, stores/days/, stores/*.rl)
    if out.resolve() == Path(db.full_path).resolve():
        raise SystemExit(f"claim --out {out}: refusing to overwrite the store being read")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    conn = relate.connect(str(out))
    cur = conn.cursor()
    cur.execute(graph.statement("memory_trip"), {"trip": trip, "name": f"{flight} {leg_id[:10]}",
                                                 "leg": {"leg_id": leg_id, "flight": flight, "date": leg_id[:10]}})
    cur.execute(graph.statement("memory_record"), memory.params(why, waits, by, trip))
    queries = [{"file": f, "text": (graph.ROOT / f).read_text(),
                "sha256": hashlib.sha256((graph.ROOT / f).read_bytes()).hexdigest()} for f in decisions.QUERY_FILES]
    cur.execute(graph.statement("claim_extras"), {"trip": trip, "queries": queries})
    conn.commit()
    cur.execute("MATCH (n) RETURN count(n) AS n")
    nodes = cur.fetchall()[0]["n"]
    cur.execute("MATCH ()-[r]->() RETURN count(r) AS n")
    rels = cur.fetchall()[0]["n"]
    conn.close()
    sha = hashlib.sha256(out.read_bytes()).hexdigest() if out.is_file() else "(directory store)"
    print(f"{out}: the claim for {leg_id} ({why['decision']}) from {cli._rel(db.path)}, {nodes} nodes and {rels} "
          f"relationships, sha256 {sha}")
    print(f"summary: {why['summary']}")
    print(f"open it: tools/relate query --database {out} \"MATCH (t:Trip)-[:HAS_DECISION]->(d:Decision)-[:ABOUT]->"
          f"(l:LegRef) RETURN t.name AS trip, l.flight AS flight, d.verdict AS verdict, d.cause AS cause\"")
    return 0


def register_claim(sub, common):
    c = common(sub.add_parser("claim", help="one flight's claim file (a private .rl)"))
    c.add_argument("--flight")
    c.add_argument("--leg-id")
    c.add_argument("--date")
    c.add_argument("--out", required=True)
    c.set_defaults(fn=cmd_claim)
