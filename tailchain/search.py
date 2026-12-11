"""Full-text search over FAA programs, then the graph (queries/search_advisories.cypher, Cypher 25 SEARCH)."""
from __future__ import annotations

import json

from tailchain import graph


def search(db, q, limit=5):
    if not str(q).strip():
        raise ValueError("search: pass some words, e.g. 'thunderstorms chicago'")
    return graph.run(db, "search_advisories", {"q": str(q), "limit": max(1, min(int(limit), 50))})


def search_text(q, rows):
    if not rows:
        return f"no FAA ground stop or delay program matches {q!r} in this store"
    out = [f"{len(rows)} FAA program{'s' if len(rows) != 1 else ''} match {q!r} (full-text, then the graph):"]
    for r in rows:
        kind = {"GS": "ground stop", "GDP": "ground delay program"}.get(r["type"], r["type"])
        why = f", {r['reason'].lower()}" if r["reason"] else ""
        out.append(f"  {r['advisory']} {kind} {r['airport']}{why}, {r['start_utc'][:16]}Z-{r['end_utc'][11:16]}Z: "
                   f"{r['waited']} flights waited while it was in force ({r['waited_min']} min), {r['under']} departed "
                   f"under it; {r['decisions_citing']} TailChain decisions cite it ({r['not_controllable']} not the "
                   f"airline's, {r['controllable']} the airline's)")
    return "\n".join(out)


def cmd_search(args):
    from tailchain import cli
    db = graph.open_store(cli.resolve_store(args.store))
    rows = search(db, " ".join(args.words), args.limit)
    print(json.dumps(rows, indent=2) if args.json else search_text(" ".join(args.words), rows))
    return 0


def register(sub, common):
    s = common(sub.add_parser("search", help="full-text search FAA programs, then the flights and decisions they touch"))
    s.add_argument("words", nargs="+")
    s.add_argument("--limit", type=int, default=5)
    s.set_defaults(fn=cmd_search)


TOOL = {"name": "search_context",
        "description": "Full-text search over the FAA ground stops and ground delay programs in the graph (Cypher 25 "
                       "SEARCH on advisory_text: program type, airport name and city, FAA reason), then the graph: "
                       "for each match, how many flights waited while it was in force (WAITED_DURING), how many "
                       "departed under it (UNDER_ADVISORY), and how many of TailChain's decisions cite it, by verdict. "
                       "Programs were in force while flights waited; never say they caused a delay.",
        "inputSchema": {"type": "object", "required": ["q"], "properties": {
            "q": {"type": "string", "description": "words, e.g. 'thunderstorms chicago' or 'Reagan ground stop'"},
            "limit": {"type": "integer", "default": 5, "description": "programs to return (at most 50)"}}},
        "annotations": {"readOnlyHint": True}}


def mcp_handler(db, args):
    return {"q": args["q"], "programs": search(db, args["q"], args.get("limit", 5))}
