"""The subcommands after `why` (design notes 07 §1): blast, origins, worst-root, precedents, mcp."""
from __future__ import annotations

import json
import sys
from pathlib import Path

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
    from tailchain import ledger, mcp, memory
    mem = str(memory.check_dir(args.memory)) if args.memory else None
    led = str(ledger.check_ledger(args.ledger)) if args.ledger else None
    if led and not Path(led).exists():
        raise SystemExit(f"--ledger {args.ledger}: no ledger there; run `tailchain ledger init --into {args.ledger}`")
    return mcp.serve(store=args.store, memory=mem, ledger=led)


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
    m.add_argument("--ledger", help="a Judgment Ledger (tailchain ledger init) whose tools this server lists")
    m.set_defaults(fn=cmd_mcp)
    register_claim(sub, common)
    register_ledger(sub)
    register_data(sub)
    from tailchain import counterfactual
    counterfactual.register(sub, common)
    from tailchain import live  # replay, watch, baseline (07 §5)
    live.register(sub, common)


def cmd_claim(args):
    """One flight's claim file: a private .rl holding a Trip, the Decision with its chain and citations, the queries
    behind it (SHA-256) and the US DOT commitment (design notes 03 §6, 11 §4)."""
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


# ---------------------------------------------------------------- the Judgment Ledger (tailchain/ledger.py)

def _default_ledger():
    from tailchain import ledger
    demo = graph.ROOT / "bundles" / "ledger-demo.rl"
    return ledger.DEFAULT_INTO if ledger.DEFAULT_INTO.exists() or not demo.exists() else demo


def cmd_ledger_init(args):
    from tailchain import ledger
    try:
        r = ledger.init(args.src, args.into, quorum=args.quorum, n=args.sample, date=args.date)
    except ledger.LedgerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    docket = f"; docket {len(r['docket'])} Decisions from {args.date}" if r["docket"] else ""
    return _emit(args, r, f"{r['ledger']}: ledger cloned from {r['from']}, {r['decisions']} Decisions "
                          f"({r['needs_judgment']} need judgment), quorum {r['quorum']}{docket}")


def cmd_ledger_show(args):
    from tailchain import ledger, ledger_mcp
    try:
        r, text = ledger_mcp.show(args.ledger or _default_ledger(), args.leg)
    except ledger.LedgerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if r is None:
        print(f"error: {text}", file=sys.stderr)
        return 1
    return _emit(args, r, text)


def cmd_ledger_summary(args):
    from tailchain import ledger, ledger_mcp
    try:
        r = ledger_mcp.summary(args.ledger or _default_ledger())
    except ledger.LedgerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(r, indent=2, default=str))
    return 0


def register_ledger(sub):
    from tailchain import ledger
    lp = sub.add_parser("ledger", help="the Judgment Ledger: agents' Judgments on TailChain's open Decisions")
    ls = lp.add_subparsers(dest="ledger_cmd", required=True)
    i = ls.add_parser("init", help="clone the public bundle into a writable ledger (a directory store)")
    i.add_argument("--from", dest="src", default=str(ledger.DEFAULT_FROM))
    i.add_argument("--into", default=str(ledger.DEFAULT_INTO))
    i.add_argument("--quorum", type=int, default=1, help="distinct agents that judge each Decision (default 1)")
    i.add_argument("--sample", type=int, help="limit the docket to N needs_judgment Decisions (lowest SHA-256 of id)")
    i.add_argument("--date", help="with --sample: the legs' date, YYYY-MM-DD")
    i.add_argument("--json", action="store_true")
    i.set_defaults(fn=cmd_ledger_init)
    s = ls.add_parser("show", help="a leg's Decision and every Judgment on it, in seq order")
    s.add_argument("leg")
    s.add_argument("--ledger", help="default stores/ledger, else bundles/ledger-demo.rl")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_ledger_show)
    m = ls.add_parser("summary", help="agreement between agents, with TailChain and with each rule (JSON)")
    m.add_argument("--ledger", help="default stores/ledger, else bundles/ledger-demo.rl")
    m.set_defaults(fn=cmd_ledger_summary)


def register_data(sub):
    """`fetch` (02 §1) and `ontology apply` (03 §7, 07 §1)."""
    f = sub.add_parser("fetch", help="download and hash-check the raw sources against data/sources.lock.json")
    f.add_argument("--months", required=True, help="2026-01..2026-09 or a comma list")
    f.add_argument("--update-lock", action="store_true", help="pin today's hashes (otherwise a mismatch is refused)")
    f.add_argument("--weather", action="store_true", help="also download IEM weather (optional, slow)")

    def _fetch(args):
        from tailchain import data
        return data.main_fetch(args)
    f.set_defaults(fn=_fetch)

    o = sub.add_parser("ontology", help="the ontology document (ontology/tailchain.yaml)")
    os_ = o.add_subparsers(dest="ontology_cmd", required=True)
    a = os_.add_parser("apply", help="apply the ontology to a COPY of a store and probe the plans")
    a.add_argument("--store", required=True, help="the copy to apply to (created from --from if absent)")
    a.add_argument("--from", dest="src", default="bundles/demo.rl")
    a.add_argument("--web", help="write the result as JSON (web/data/ontology.json shape) to this file")

    def _apply(args):
        from tailchain import ontology
        return ontology.main_apply(args)
    a.set_defaults(fn=_apply)
