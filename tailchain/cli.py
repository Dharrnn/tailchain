"""The `tailchain` command (design notes 07-cli-and-mcp.md §1)."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from tailchain import build, graph, mcp

ROOT = graph.ROOT
DEMO = ROOT / "bundles" / "demo.rl"


def resolve_store(store=None, date=None):
    """--store, else $TAILCHAIN_STORE, else by the command's date: day store, month store, else the demo bundle."""
    if store:
        return Path(store)
    if os.environ.get("TAILCHAIN_STORE"):
        return Path(os.environ["TAILCHAIN_STORE"])
    if date:
        for p in (ROOT / "stores" / "days" / f"{date[:10]}.rl", ROOT / "stores" / f"{date[:7]}.rl"):
            if p.exists():
                return p
        return DEMO
    month = ROOT / "stores" / "2026-09.rl"
    return month if month.exists() else DEMO


def _rel(p):
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


# ---------------------------------------------------------------- why

def _tail_break(db, out, res):
    """no_link means no linked earlier leg; if the tail has an earlier unlinked one, say so (end tail_break)."""
    anchor = res["path"][0]
    prev = graph.run(db, "tail_previous", {"id": res["leg_id"]}) if anchor.get("tail") else []
    if not prev:
        return
    p = prev[0]
    name = f"{p['carrier']}{p['flight']} {p['origin']}→{p['dest']} ({p['leg_id']})"
    broke = f"this aircraft's previous leg in the data, {name}, does not connect to {anchor['origin']} (an aircraft swap or a conflicting tail record)"
    if p["dest"] == anchor["origin"] and p.get("sched_arr_utc"):
        gap = graph._mins(anchor["sched_dep_utc"]) - graph._mins(p["sched_arr_utc"])
        land, dep = str(p["sched_arr_utc"])[11:16], str(anchor["sched_dep_utc"])[11:16]
        if gap < build.GAP_MIN:
            broke = (f"this aircraft's previous leg in the data, {name}, is scheduled to land at {anchor['origin']} at "
                     f"{land}Z, after this flight's {dep}Z departure (an aircraft swap or overlapping schedule records)")
        elif gap > build.GAP_MAX:
            broke = (f"this aircraft's previous leg in the data, {name}, is scheduled to land at {anchor['origin']} at "
                     f"{land}Z on {str(p['sched_arr_utc'])[:10]}, more than 24 h before this flight's {dep}Z departure "
                     f"(outside the 24 h window in which legs are linked)")
    old = mcp.END_PHRASE["no_link"]
    assert old in out["summary"]
    out["summary"] = out["summary"].replace(old, broke)
    out["end"] = "tail_break"
    if res.get("reason"):
        res["reason"] = res["reason"].replace("no earlier leg on this aircraft", broke)


def why_answer(db, leg_id, as_of=None):
    """mcp._why's core: the walk, then the decision chain, with the path for display."""
    res = graph.why(db, leg_id, as_of=as_of)
    out = mcp.decision_chain(res, as_of=as_of)
    if out.get("end") == "no_link":
        _tail_break(db, out, res)
    out.update(leg_id=leg_id, found=res["found"], status=res.get("status"), reason=res.get("reason"),
               path=res.get("path", []), store=_rel(db.path), as_of=res.get("as_of"))
    return out


def _delay_status(h):
    if h["cancelled"]:
        return f"cancelled ({mcp.CANCEL_CAUSE.get(h.get('cancel_code'), 'unknown')})"
    if h["arr_delay"] is None:
        return "no arrival (diverted)"
    if h["arr_delay"] < 0:
        return f"{h['arr_delay']} min"
    parts = [f"+{h['arr_delay']} late"]
    if h.get("absorbed_min"):
        parts.append(f"{h['absorbed_min']} absorbed by turn")
    if h.get("passed_min"):
        parts.append(f"+{h['passed_min']} passed on")
    return ", ".join(parts)


def _bts(h):
    b = h.get("bts")
    return f" (BTS {b})" if b and b != "none" else ""


def why_text(ans):
    if not ans["found"]:
        return f"no leg {ans['leg_id']} in this store"
    lines = [f"decision: {ans['decision']} (confidence {ans['confidence']}"
             + (", needs judgment" if ans["needs_judgment"] and ans["decision"] not in ("not_late", "not_yet_known")
                else "") + ")",
             f"summary: {ans['summary']}"]
    path = ans["path"]
    anchor = path[0]
    root = ans["root"]
    if ans["decision"] not in ("not_late", "not_yet_known"):
        if root:
            k = root["hops_back"]
            where = "this flight itself" if k == 0 else f"{k} hop{'s' if k != 1 else ''} back"
            mins = f" {root['minutes']} min" if root.get("minutes") is not None else ""
            lines.append(f"root: {root['leg_id']} ({root['cause']}{mins}, {where})")
        else:
            lines.append(f"root: none ({ans.get('reason') or 'no root'}; end {ans.get('end')})")
    name = f"{anchor['carrier']}{anchor['flight']} {anchor['origin']}→{anchor['dest']} {anchor['leg_id'][:10]}"
    if ans["decision"] == "not_yet_known":
        lines.append(f"  {name} not flown yet as of {ans.get('as_of')} (scheduled {anchor['sched_dep_utc']}): "
                     f"outcome not known")
    elif anchor["cancelled"]:
        lines.append(f"  {name} cancelled ({mcp.CANCEL_CAUSE.get(anchor.get('cancel_code'), 'unknown')}){_bts(anchor)}")
    elif anchor["arr_delay"] is None:
        lines.append(f"  {name} no arrival (diverted); not late")
    elif ans["decision"] == "not_late":
        lines.append(f"  {name} {anchor['arr_delay']:+d} min; not late")
    else:
        lines.append(f"  {name} {anchor['arr_delay']:+d} min{_bts(anchor)}")
    if ans["decision"] not in ("not_late", "not_yet_known"):
        upto = root["hops_back"] if root else 1
        for h in path[1:upto + 1]:
            tag = f" [root: {ans['reason']}]" if root and h["leg_id"] == root["leg_id"] and ans.get("reason") else ""
            lines.append(f"  ← {h['tail']} {h['carrier']}{h['flight']} {h['origin']}→{h['dest']} {h['leg_id'][:10]} "
                         f"{_delay_status(h)}{_bts(h)}{tag}")
    lines.append(f"verify: {ans['verify']}")
    return "\n".join(lines)


def cmd_why(args):
    date = args.date or (args.leg[:10] if graph.LEG_RE.match(args.leg) else None)
    db = graph.open_store(resolve_store(args.store, date))
    marketed = {}
    try:
        leg_id = graph.resolve_leg(db, args.leg, args.date, marketed=marketed)
    except graph.Ambiguous as e:
        print(str(e))
        return 2
    graph.require_date(db, leg_id[:10])
    ans = why_answer(db, leg_id, as_of=args.as_of)
    if marketed and not args.json:
        print(f"note: {marketed['text']}")
    if args.json:
        if marketed:
            ans = {**ans, "marketed_as": {k: marketed[k] for k in ("flight", "operated_as", "leg_id")}}
        print(json.dumps(ans, indent=2, default=str))
    else:
        print(why_text(ans))
    return 0 if ans["found"] else 1


def cmd_build(args):
    if not args.demo:
        from tailchain import months
        months.build_month(args.month)
        return 0
    if args.month != "2026-09":
        raise SystemExit("build: the demo bundle is September only: tailchain build --month 2026-09 --demo")
    from tailchain import demo
    demo.main(str(DEMO))
    print(f"built {_rel(DEMO)}")
    return 0


def cmd_decisions(args):
    from tailchain import decisions
    bundles = (ROOT / "bundles").resolve()
    if bundles in Path(args.store).expanduser().resolve().parents:
        raise SystemExit(f"decisions --store {args.store}: refusing to rewrite a committed bundle in place; "
                         "copy it first, or rebuild with: tailchain build --month 2026-09 --demo")
    print(decisions.run(args.store, args.computed_at))
    return 0


# ---------------------------------------------------------------- entry

def main(argv=None):
    p = argparse.ArgumentParser(prog="tailchain", description="Why was my flight late, and was it the airline?")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--store")
        sp.add_argument("--as-of", default=os.environ.get("TAILCHAIN_AS_OF"))
        return sp

    w = common(sub.add_parser("why", help="the walk back along the aircraft and the verdict"))
    w.add_argument("leg")
    w.add_argument("--date")
    w.set_defaults(fn=cmd_why)

    b = sub.add_parser("build", help="build the demo bundle from the raw September files (04 §3)")
    b.add_argument("--month", required=True)
    b.add_argument("--demo", action="store_true")
    b.set_defaults(fn=cmd_build)
    d = sub.add_parser("decisions", help="write Decision nodes into a store (04 §4)")
    d.add_argument("--store", required=True)
    d.add_argument("--computed-at")
    d.set_defaults(fn=cmd_decisions)

    from tailchain import search
    search.register(sub, common)
    from tailchain import similar
    similar.register(sub, common)
    try:
        from tailchain import commands
        commands.register(sub, common)
    except ImportError:
        pass

    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except graph.NoCoverage as e:
        if getattr(args, "json", False):
            print(json.dumps({"error": str(e), "covered": False}))
        print(f"error: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # a Relate error
        if type(e).__module__.startswith("relate"):
            print(f"error: {e}", file=sys.stderr)
            return 1
        raise


if __name__ == "__main__":
    sys.exit(main())
