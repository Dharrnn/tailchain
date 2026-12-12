"""TailChain's answer to "why was it late?" and the MCP server (design notes 05 §7, 07 §2).

The decision chain below is verbatim from 05-decision-logic.md §7."""
from __future__ import annotations

import os
import urllib.parse

from tailchain import graph

CANCEL_CAUSE = {"A": "carrier", "B": "weather", "C": "NAS", "D": "security"}   # BTS cancellation codes
CONTROL = {"carrier": "controllable", "NAS": "not_controllable", "weather": "not_controllable",
           "security": "not_controllable"}                                     # anything else: untraceable
PHRASE = {"carrier": "a carrier (airline) delay", "NAS": "an air-traffic (NAS) delay", "weather": "a weather delay",
          "security": "a security delay"}
HARD_RULE, SOFT_RULE = "bts-codes-v1", "slack-aware"
WEB_BASE = os.environ.get("TAILCHAIN_WEB_BASE", "web/")

def root_cause(leg):
    """(cause, minutes) of a root from BTS's own codes; 'unknown' when BTS gives no own cause or codes it late
    aircraft as well (the trace ran out, not a root)."""
    if leg["cancelled"]:
        return CANCEL_CAUSE.get(leg.get("cancel_code"), "unknown"), None
    label, mins = graph._cause(leg, graph.OWN_CAUSES)
    if label is None or graph._bts_check(leg, "own", 15) == "disagrees":
        return "unknown", leg.get("late_aircraft_min") or 0
    return label.split()[0], mins          # "carrier delay" -> "carrier", "NAS delay" -> "NAS"

def _own_root(anchor):
    """The asked leg as its own root: nothing upstream explains it, an own cause is known and late aircraft < 15.
    A leg's late-aircraft minutes never root at that leg (2026-09-21:F9:2471:EWR: late aircraft 1151, carrier 31,
    inbound diverted -> untraceable)."""
    late = anchor["cancelled"] or (anchor.get("arr_delay") or 0) >= 15
    own = anchor["cancelled"] or (anchor.get("late_aircraft_min") or 0) < 15
    return anchor if late and own and root_cause(anchor)[0] != "unknown" else None

END_PHRASE = {"no_link": "no earlier leg on this aircraft is in the data",
              "inbound_cancelled": "the inbound {inb} was cancelled, which the slack-aware rule does not blame",
              "inbound_diverted": "the inbound {inb} diverted (no arrival)",
              "inbound_uncoded": "the inbound {inb} arrived {d} min (under 15 late)",
              "absorbed_by_turn": "the inbound {inb}'s {d} min were absorbed by the scheduled turn"}

def _untraced(name, what, path, end):
    anchor = path[0]
    la = anchor.get("late_aircraft_min") or 0
    inb = path[1] if len(path) > 1 else None
    coded = (f"BTS codes {la} min of it late aircraft" if la >= 15 and not anchor["cancelled"]
             else "BTS codes no own cause on it")
    ends = END_PHRASE[end].format(inb=inb and _leg_name(inb), d=inb and inb["arr_delay"] is not None
                                  and f"{inb['arr_delay']:+d}")
    own, mins = graph._cause(anchor, graph.OWN_CAUSES)
    also = f" (BTS also codes {mins} min {own} on this flight itself)" if own and not anchor["cancelled"] else ""
    return (f"{name} {what}; {coded}, but {ends}, so the trace ends there and this data cannot say whether the "
            f"airline caused it{also}.")

def _leg_name(leg):
    return f"{leg['carrier']}{leg['flight']} {leg['origin']}→{leg['dest']}"

def _span(anchor, root):   # scheduled: root's departure to the anchor's arrival
    m = graph._mins(anchor["sched_arr_utc"]) - graph._mins(root["sched_dep_utc"])
    return m, f"{m // 60} h {m % 60} min"

def decision_chain(res, as_of=None):
    leg = res["leg_id"]
    verify = f".venv/bin/python -m tailchain.cli why {leg} --json" + (f" --as-of {as_of}" if as_of else "")
    out = {"decision": "untraceable", "summary": None, "root": None, "confidence": "low", "verify": verify,
           "needs_judgment": True, "end": None, "chain": [],
           "rules": {"hard": HARD_RULE, "soft": SOFT_RULE, "agree": True, "hard_root": None},
           "open": f"{WEB_BASE}?leg={urllib.parse.quote(leg, safe=':')}"}
    if not res["found"]:
        out["summary"] = f"No leg {leg} in this store."
        return out
    path, anchor = res["path"], res["path"][0]
    name = _leg_name(anchor)
    if res["status"] == "not late":
        return {**out, "decision": "not_late", "needs_judgment": False, "confidence": "high",
                "chain": [_hop(anchor, "asked")],
                "summary": (f"{name} was diverted: BTS records no arrival delay for it, nothing to explain."
                            if anchor["arr_delay"] is None else
                            f"{name} arrived {anchor['arr_delay']:+d} min: not late (under 15 min), "
                            f"nothing to explain.")}
    if res["status"] not in ("late", "cancelled"):  # as_of hides the outcome: not yet an answer, not untraceable
        flown = "has departed but not landed yet" if res["status"] == "departed" else "has not flown yet"
        return {**out, "decision": "not_yet_known", "needs_judgment": False, "confidence": "high",
                "chain": [_hop(anchor, "asked")],
                "summary": f"As of {as_of}, {name} (scheduled {anchor['sched_dep_utc']}) {flown}: outcome not known."}
    soft = res["root"] or _own_root(anchor)
    hard = graph.bts_rule_root(path) or _own_root(anchor)
    agree = (soft and soft["leg_id"]) == (hard and hard["leg_id"])
    out["rules"].update(agree=agree, hard_root=hard and {"leg_id": hard["leg_id"], "cause": root_cause(hard)[0],
                                                          "hops_back": hard["hops"]})
    what = "was cancelled" if anchor["cancelled"] else f"arrived {anchor['arr_delay']:+d} min late"
    if soft is None:
        out["end"] = res.get("end") or graph.trace_end(path)
        out["chain"] = [_hop(anchor, "asked")]
        out["summary"] = _untraced(name, what, path, out["end"])
        return out
    cause, mins = root_cause(soft)
    k = soft["hops"]
    out["root"] = {"leg_id": soft["leg_id"], "cause": cause, "minutes": mins, "hops_back": k,
                   "cancel_code": soft.get("cancel_code") if soft["cancelled"] else None}
    added = _added(path, k)
    out["chain"] = [_hop(h, "root" if h is soft and k else "asked" if h is anchor else "inherited", added.get(i))
                    for i, h in reversed(list(enumerate(path[:k + 1])))]            # oldest first
    where = "on this flight itself" if k == 0 else (
        f"{k} flight{'s' if k > 1 else ''} back ({_span(anchor, soft)[1]} earlier, scheduled) on {_leg_name(soft)}")
    out["root"]["span_min"] = _span(anchor, soft)[0] if k else 0
    started = (f"cancelled (BTS code {soft['cancel_code']}, {cause})" if soft["cancelled"] else
               f"{PHRASE.get(cause, 'a delay')} of {mins} min")
    decision = CONTROL.get(cause, "untraceable")
    verdict = {"controllable": "so it was the airline's own delay",
               "not_controllable": f"so it was not the airline's own delay (BTS: {cause})",
               "untraceable": "but BTS codes that leg late-aircraft as well (or gives no cause), so the trace stops "
                              "short of the real start and this data cannot say whether the airline caused it"}[decision]
    more = "".join(f" (+{a['minutes']} min added on {_leg_name(path[i])}, BTS: {a['bts']})" for i, a in
                   sorted(added.items(), reverse=True))
    own, own_min = graph._cause(anchor, graph.OWN_CAUSES) if k else (None, 0)   # AA2976: 511 carrier min of its own
    also = f" (BTS also codes {own_min} min {own} on this flight itself)" if own and not anchor["cancelled"] else ""
    out["summary"] = f"{name} {what}; it started {where}: {started}, {verdict}{more}{also}."
    hops_disagree = any(h["bts"] == "disagrees" for h in out["chain"])
    hard_decision = CONTROL.get(root_cause(hard)[0], "untraceable") if hard else "untraceable"
    out.update(decision=decision, needs_judgment=decision == "untraceable" or not agree,
               confidence="low" if decision == "untraceable" or hard_decision != decision
               else "high" if agree and not hops_disagree else "medium")
    return out

def _hop(h, role, added=None):
    return {"leg_id": h["leg_id"], "role": role, "arr_delay": h.get("arr_delay"), "bts": h.get("bts") or "none",
            "passed_min": h.get("passed_min"), "added": added}

OWN_SHORT = (("carrier_min", "carrier"), ("weather_min", "weather"), ("nas_min", "NAS"), ("security_min", "security"))

def _added(path, k):
    """Inherited hops strictly between the root path[k] and the asked leg that started delay of their own: BTS codes
    >= 15 own-cause minutes on them and they arrived later than the delay passed into them. The root still decides;
    this keeps a re-origination visible (DL3161 2026-09-21: '+85 min added on DL2799 BWI→ATL, BTS: NAS 74, carrier 8').
    """
    out = {}
    for i in range(1, k):
        h, passed_in = path[i], path[i + 1].get("passed_min")
        own = sorted(((h.get(f) or 0, lab) for f, lab in OWN_SHORT if (h.get(f) or 0) > 0), key=lambda x: -x[0])
        if h.get("arr_delay") is None or passed_in is None or sum(m for m, _ in own) < 15:
            continue
        if h["arr_delay"] - passed_in > 0:
            out[i] = {"minutes": h["arr_delay"] - passed_in, "bts": ", ".join(f"{lab} {m}" for m, lab in own)}
    return out


# ================================================================ the MCP server (design notes 07 §2)
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
from collections import OrderedDict  # noqa: E402

_DATE_RE = r"^\d{4}-\d{2}-\d{2}$"
_UTC_RE = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?Z?$"
_ID = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}:[A-Za-z0-9]{2}:\d{1,4}:[A-Za-z]{3}$",
       "description": "Leg id <date>:<carrier>:<flight>:<origin>, e.g. 2026-09-21:DL:1412:SFO"}
_FLIGHT = {"carrier": {"type": "string", "description": "two-character carrier code, e.g. DL; optional when flight "
                                                        "includes it (DL1018)"},
           "flight": {"type": "string", "description": "carrier and number, e.g. DL1018, or the number, e.g. 1018, with "
                                                       "carrier. A number alone is looked up under every carrier: "
                                                       "flight_lookup lists them all, why_late returns them as candidates"},
           "date": {"type": "string", "pattern": _DATE_RE, "description": "YYYY-MM-DD, the scheduled local departure date"}}
_ASOF = {"as_of": {"type": "string", "pattern": _UTC_RE, "description": "optional UTC cut-off (ISO): outcomes after it are hidden. "
                                                                        "Defaults to $TAILCHAIN_AS_OF if set."}}
TOOLS = [
    {"name": "why_late",
     "description": "Was it the airline? Decision first: decision (controllable = the airline's own carrier delay "
                    "or cancel code A; not_controllable = NAS, weather or security; untraceable = this data cannot "
                    "tell; not_late = arrived under 15 min late; not_yet_known = as_of is before the leg landed), a one-line "
                    "summary, the root {leg_id, cause, minutes, hops_back} (none when nothing upstream explains it: then end "
                    "names where the trace stops: no_link, tail_break (the tail's previous leg does not connect), inbound_cancelled, inbound_diverted, inbound_uncoded or "
                    "absorbed_by_turn; a leg BTS codes late aircraft >= 15 min is never its own root), the chain from the "
                    "root to the asked leg with "
                    "BTS checks, both root rules (hard bts-codes-v1, soft slack-aware) and whether they agree, "
                    "confidence, needs_judgment, a verify CLI command and an open deep link. Then the full path back "
                    "along the aircraft's tail with delays, cancel codes and BTS delay-cause minutes. BTS cancel codes A-D apply only "
                    "to cancellations; a delay's cause is root.cause_label.",
     "inputSchema": {"type": "object", "properties": {"leg_id": _ID, **_FLIGHT, **_ASOF}, "anyOf": [
         {"required": ["leg_id"]}, {"required": ["flight", "date"]}]}},
    {"name": "blast_radius",
     "description": "Disruption footprint: airports within radius_km of an airport, departures from them cancelled "
                    "in [from, to), and the downstream legs those aircraft reach in 1-4 tail hops.",
     "inputSchema": {"type": "object", "required": ["airport", "from", "to"], "properties": {
         "airport": {"type": "string", "description": "IATA code, e.g. PHL"},
         "from": {"type": "string", "pattern": _UTC_RE, "description": "UTC, e.g. 2026-09-21T00:00:00"},
         "to": {"type": "string", "pattern": _UTC_RE, "description": "UTC, exclusive, e.g. 2026-09-22T00:00:00"},
         "radius_km": {"type": "number", "default": 300}, **_ASOF}}},
    {"name": "flight_lookup",
     "description": "Carrier, flight number and date to Leg (one flight number can have several origins). A "
                    "number with no carrier returns that number's legs under every carrier.",
     "inputSchema": {"type": "object", "required": ["flight", "date"], "properties": _FLIGHT}},
    {"name": "at_risk",
     "description": "Legs scheduled to depart 2 to 3 h after `at`, ranked by Amendment 2's calibrated graph "
                    "model (gbm5_g2ap, features known at `at` only): probability, rank among all candidates, and "
                    "alert for the top 5% (the registered alert budget). Works on a fresh clone (demo bundle dates).",
     "inputSchema": {"type": "object", "required": ["at"], "properties": {
         "at": {"type": "string", "pattern": _UTC_RE, "description": "UTC prediction time (also the default as_of)"},
         "limit": {"type": "integer", "default": 20}}}},
    {"name": "origins_at",
     "description": "Where did an airport-day's late-aircraft minutes start? Every departure from the airport on the "
                    "date (not cancelled, BTS late aircraft >= 15 min) is traced to its root by the hard rule "
                    "bts-codes-v1 (as why_late's rules.hard_root). Returns the minutes and shares by root cause "
                    "(carrier, NAS, weather, security, untraceable), by root airport, the top root airport, and "
                    "every traced leg.",
     "inputSchema": {"type": "object", "required": ["airport", "date"], "properties": {
         "airport": {"type": "string", "description": "IATA code, e.g. ORD"},
         "date": {"type": "string", "pattern": _DATE_RE, "description": "YYYY-MM-DD (scheduled local departure date)"}}}},
    {"name": "worst_root",
     "description": "Which leg explains the most late-aircraft minutes in a region on a date? Same population and "
                    "rule as origins_at, over a list of airports (or every airport within radius_km of a centre); "
                    "root legs ranked by the late-aircraft minutes they explain.",
     "inputSchema": {"type": "object", "required": ["date"], "properties": {
         "airports": {"type": "array", "items": {"type": "string"}, "description": "IATA codes"},
         "centre": {"type": "string", "description": "IATA code, used when airports is not given"},
         "radius_km": {"type": "number", "default": 300},
         "date": {"type": "string", "pattern": _DATE_RE, "description": "YYYY-MM-DD"}},
         "anyOf": [{"required": ["airports"]}, {"required": ["centre"]}]}},
    {"name": "precedents",
     "description": "Has this happened before, and what was decided? TailChain writes the verdict why_late gives for "
                    "every late or cancelled leg into the graph as a Decision node (derived, not BTS source data). For "
                    "the Decision about the asked leg, the Decisions about earlier departures that share its root "
                    "airport (root_airport), its cause at that airport (same_cause), an FAA ground stop it cites "
                    "(advisory) or its aircraft (tail): per group, how many, their verdicts, and the most recent with "
                    "decision_id (why:<leg id>) to cite.",
     "inputSchema": {"type": "object", "properties": {"leg_id": _ID, **_FLIGHT, "limit": {
         "type": "integer", "default": 5, "description": "decisions listed per group, most recent first (at most 50)"}},
         "anyOf": [{"required": ["leg_id"]}, {"required": ["flight", "date"]}]}},
]
for _t in TOOLS:
    _t["annotations"] = {"readOnlyHint": True}  # every tool reads a read-only store
# Listed, and callable, only when the server runs with --memory DIR: it writes into that store, never the public one.
WRITE_TOOLS = [
    {"name": "record_decision",
     "description": "Write why_late's answer for a leg into your own graph: the private store this server was started "
                    "with (--memory DIR), never the public data. One transaction: a Decision why:<leg id>@<by> ABOUT the "
                    "leg, ROOTED_AT where the delay began, CHAIN to each leg the walk read (with BTS's own minutes) and "
                    "CITES each FAA program in force while the root leg waited. Asking again updates that Decision "
                    "(MERGE). seq is the commit's number in that store: one writer holds it at a time, so two agents' "
                    "writes serialise, each all or nothing. precedents then lists it first ('you asked before').",
     "inputSchema": {"type": "object", "properties": {"leg_id": _ID, **_FLIGHT,
         "by": {"type": "string", "description": "who is writing: an agent's or a person's name (default 'agent')"},
         "trip": {"type": "string", "description": "optional: the id of a trip in that store to link the Decision to"}},
         "anyOf": [{"required": ["leg_id"]}, {"required": ["flight", "date"]}]},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True}},
]
# Listed, and callable, only when the server runs with --ledger DIR: the Judgment Ledger (tailchain/ledger_mcp.py).
from tailchain.ledger_mcp import TOOLS as LEDGER_TOOLS  # noqa: E402
_NULLABLE = lambda t: {"type": [t, "null"]}  # noqa: E731
# why_late's structuredContent (sent from protocol 2025-06-18, which added outputSchema). Loose on purpose: the keys
# every successful answer has, typed; the hop and evidence objects are open.
TOOLS[0]["outputSchema"] = {"type": "object", "required": [
    "decision", "summary", "root", "chain", "rules", "confidence", "needs_judgment", "verify", "open", "leg_id",
    "found"],
    "properties": {
        "decision": {"enum": ["controllable", "not_controllable", "untraceable", "not_late", "not_yet_known"]},
        "summary": {"type": "string"}, "root": _NULLABLE("object"), "chain": {"type": "array", "items": {"type": "object"}},
        "rules": {"type": "object", "required": ["hard", "soft", "agree", "hard_root"]},
        "confidence": {"enum": ["high", "medium", "low"]}, "needs_judgment": {"type": "boolean"},
        "verify": {"type": "string"}, "open": {"type": "string"}, "end": _NULLABLE("string"),
        "leg_id": {"type": "string"}, "found": {"type": "boolean"}, "status": _NULLABLE("string"),
        "reason": _NULLABLE("string"), "path": {"type": "array", "items": {"type": "object"}},
        "evidence": {"type": "object"}, "store": _NULLABLE("string")}}
# This rebuild has no trained at-risk model (the original's gbm5_g2ap, 12-evaluation.md), so the tool is not listed:
# an agent must never be offered a tool whose description promises a model that is not here.
TOOLS = [t for t in TOOLS if t["name"] != "at_risk"]
from tailchain import search as _search_mod  # noqa: E402
TOOLS.append(_search_mod.TOOL)
from tailchain import similar as _similar_mod  # noqa: E402
TOOLS.append(_similar_mod.TOOL)
from tailchain import counterfactual as _cf  # noqa: E402  (what_if_on_time: a rolled-back Relate what-if)
TOOLS.append(_cf.MCP_TOOL)
from tailchain import live as _live  # noqa: E402  (knock_on_alerts: the live watcher's alerts at an instant, read-only)
TOOLS.append(_live.MCP_TOOL)
STRUCTURED = "2025-06-18"  # first revision with structuredContent and outputSchema
INSTRUCTIONS = ("TailChain answers why a past US flight (BTS On-Time data) was late, and whether it was the airline's own "
                "delay, by walking the aircraft's earlier legs (NEXT_ON_TAIL). Start with why_late (leg_id, or flight + "
                "date); a flight number without a carrier, or several legs, comes back as an isError result listing the "
                "candidate leg ids. Quote BTS minutes, never call 'untraceable' either answer, and return the answer's "
                "verify command with any claim.")

PROTOCOLS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")  # initialize echoes the client's if listed
PROTOCOL = PROTOCOLS[-1]
VERSION = "0.1.0"
_session = {"protocol": PROTOCOL}       # one session per process; serve() sets _session["memory"] = memory
_EMPTY = (None, "", [])                 # an argument counts as missing when it is one of these
MAX_ROWS = int(os.environ.get("TAILCHAIN_MCP_MAX_ROWS") or 50)
MAX_DOWNSTREAM = 20
OPEN_STORES = 2


class ToolError(Exception):
    """A tool answer that is an error the agent can act on: sent as an isError result carrying `payload`."""
    def __init__(self, payload):
        super().__init__(payload["error"])
        self.payload = payload


def arg_error(name, args):
    """None when `args` satisfies the tool's inputSchema (required, anyOf, string pattern, number type), else a message
    saying what is missing or wrong, for an isError result the agent can correct from."""
    if not isinstance(args, dict):
        return f"{name}: arguments must be an object"
    schema = next(t["inputSchema"] for t in TOOLS + WRITE_TOOLS + LEDGER_TOOLS if t["name"] == name)
    props = schema["properties"]
    missing = [k for k in schema.get("required", []) if args.get(k) in _EMPTY]
    alts = [a["required"] for a in schema.get("anyOf", [])]
    if alts and not any(all(args.get(k) not in _EMPTY for k in a) for a in alts):
        given = [a for a in alts if any(args.get(k) not in _EMPTY for k in a)]
        near = min(given or alts, key=lambda a: sum(args.get(k) in _EMPTY for k in a))
        missing += [k for k in near if args.get(k) in _EMPTY and k not in missing]
        others = " or ".join(" + ".join(a) for a in alts if a is not near)
        if missing:
            have = [k for k in near if k not in missing]
            return (f"{name}: missing {', '.join(missing)}" + (f" (needed with {' + '.join(have)})" if have else "")
                    + f"; or pass {others}. " + "; ".join(f"{k}: {props[k]['description']}" for k in missing))
    if missing:
        return f"{name}: missing {', '.join(missing)}. " + "; ".join(f"{k}: {props[k]['description']}" for k in missing)
    for k, v in args.items():
        p = props.get(k)
        if p is None or v in _EMPTY:
            continue
        want = p.get("type")
        if want == "string" and not isinstance(v, (str, int)) or want == "array" and not isinstance(v, (list, str)):
            return f"{name}: {k} must be a {want}, got {v!r}"
        if want in ("number", "integer"):
            try:
                float(v) if want == "number" else int(v)
            except (TypeError, ValueError):
                return f"{name}: {k} must be a {want}, got {v!r}"
        if "pattern" in p and not re.match(p["pattern"], str(v)):
            return f"{name}: {k} {v!r} is not valid: {p['description']}"
    return None


# ---------------------------------------------------------------- store routing

_routed = OrderedDict()   # path -> open read-only connection, least recently used first


def _route(args):
    """The store for a call's date (leg_id's first 10 characters, else date, from or at), through an LRU of 2."""
    from tailchain import cli
    day = next((str(args[k])[:10] for k in ("leg_id", "date", "from", "at") if args.get(k)), None)
    path = str(cli.resolve_store(None, day))
    if path in _routed:
        _routed.move_to_end(path)
        return _routed[path]
    while len(_routed) >= OPEN_STORES:
        _routed.popitem(last=False)[1].close()
    db = graph.open_store(path)
    db.tailchain_store = cli._rel(path)
    _routed[path] = db
    return db


def close_routed():
    while _routed:
        _routed.popitem(last=False)[1].close()


def _as_of(args):
    return args.get("as_of") or os.environ.get("TAILCHAIN_AS_OF") or None


# ---------------------------------------------------------------- flight arguments

def _split_flight(args):
    """(carrier, number) from leg-free arguments, or a ToolError when `flight` is not a flight number. carrier is None
    for a bare number."""
    flight = re.sub(r"\s+", "", str(args["flight"])).upper()
    carrier = re.sub(r"\s+", "", str(args.get("carrier") or "")).upper() or None
    if carrier and re.fullmatch(r"\d{1,4}", flight):
        return carrier, flight
    if carrier and flight.startswith(carrier) and re.fullmatch(r"\d{1,4}", flight[len(carrier):]):
        return carrier, flight[len(carrier):]
    m = graph.FLIGHT_RE.match(flight)
    if m:
        return m.group(1), m.group(2)
    if graph.NUMBER_RE.match(flight):
        return None, flight
    raise ToolError({"found": False, "error": f"flight {args['flight']} is not a flight number: pass e.g. DL1018, or "
                     f"carrier DL with flight 1018, or a number alone (1018) to list it under every carrier"})


def _under_every_carrier(db, number, date):
    found = []
    for c in sorted(graph.min_turn_table()["carrier"]):
        for r in graph.lookup(db, c, number, date):
            found.append((r["sched_dep_utc"], f"{c}{int(number)}", r))
    found.sort(key=lambda x: x[0])
    return found


def _bare_number(db, number, date):
    found = _under_every_carrier(db, number, date)
    if not found:
        raise ToolError({"found": False, "error": f"No flight number {int(number)} on {date} under any carrier."})
    listed = ", ".join(f"{name} {r['origin']}→{r['dest']} ({r['leg_id']})" for _, name, r in found)
    raise ToolError({"found": False, "candidates": [r["leg_id"] for _, _, r in found], "candidates_total": len(found),
                     "error": f"flight {number} has no carrier code: pass carrier, or one candidate's leg_id. "
                              f"{number} on {date}: {listed}"})


def _leg_of(db, args, marketed=None):
    """The one leg id a why_late/precedents/record_decision call asks about. A codeshare number (AA5376 for the
    leg OH5376) resolves too; a dict passed as `marketed` is then filled with graph.marketed_note()."""
    if args.get("leg_id"):
        return str(args["leg_id"])
    carrier, number = _split_flight(args)
    graph.require_date(db, args["date"])
    if carrier is None:
        _bare_number(db, number, args["date"])
    rows = graph.lookup(db, carrier, number, args["date"])
    if not rows:
        rows = graph.lookup_marketed(db, carrier, number, args["date"])
        if len(rows) == 1 and marketed is not None:
            marketed.update(graph.marketed_note(carrier, number, rows[0]))
    if len(rows) != 1:
        name = f"{carrier}{int(number)}"
        raise ToolError({"found": False, "candidates": [r["leg_id"] for r in rows], "candidates_total": len(rows),
                         "error": f"{len(rows)} legs match {name} on {args['date']}"
                                  + ("; pass one candidate's leg_id" if rows else "")})
    return rows[0]["leg_id"]


# ---------------------------------------------------------------- handlers

CAUSE_LABELS = {"carrier": "carrier: the airline's own delay", "NAS": "air traffic (NAS): not the airline's",
                "weather": "weather: not the airline's", "security": "security: not the airline's",
                "unknown": "unknown: the data cannot tell"}
CANCEL_CODE_MEANING = {"A": "A carrier", "B": "B weather", "C": "C NAS", "D": "D security"}


def _labelled_root(root):
    """root plus cause_label (and cancel_code_meaning for a cancellation); existing keys keep their order."""
    out = dict(root)
    out["cause_label"] = CAUSE_LABELS.get(root.get("cause"), CAUSE_LABELS["unknown"])
    if root.get("cancel_code") or root.get("cancelled"):
        meaning = CANCEL_CODE_MEANING.get(root.get("cancel_code"))
        if meaning:
            out["cancel_code_meaning"] = meaning
    return out


def _why(db, args):
    from tailchain import cli
    marketed = {}
    leg_id, as_of = _leg_of(db, args, marketed), _as_of(args)
    graph.require_date(db, leg_id[:10])
    ans = cli.why_answer(db, leg_id, as_of=as_of)
    path = ans["path"]
    out = {k: ans[k] for k in ("decision", "summary", "root", "confidence", "verify", "needs_judgment", "end",
                               "chain", "rules", "open", "leg_id", "found", "status", "reason")}
    if ans.get("as_of"):
        out["as_of"] = ans["as_of"]
    if out["root"]:
        out["root"] = _labelled_root(out["root"])
    out["path"] = path[:MAX_ROWS]
    out["evidence"] = {"cypher": "queries/why_late.cypher", "pattern": "(l)<-[:NEXT_ON_TAIL*1..6]-(u)",
                       "anchor": leg_id, "path_leg_ids": [h["leg_id"] for h in path],
                       "rows_truncated": len(path) > MAX_ROWS}
    if marketed:
        out["marketed_as"] = {k: marketed[k] for k in ("flight", "operated_as", "leg_id")}
    from tailchain import commitments
    dot = commitments.for_answer(db, ans)  # controllable answers only: what DOT's dashboard lists for that airline
    if dot:
        out["dot_commitments"] = dot
    return out


def _blast(db, args):
    from tailchain import blast
    r = blast.blast(db, args["airport"], str(args["from"]), str(args["to"]), float(args.get("radius_km") or 300),
                    as_of=_as_of(args), tie_by_id=True)
    if not r["found"]:
        return r
    cancelled = []
    for x in r["cancelled"][:MAX_ROWS]:
        cancelled.append({**x, "downstream_total": len(x["downstream"]), "downstream": x["downstream"][:MAX_DOWNSTREAM]})
    return {"found": True, "airport": r["airport"], "radius_km": r["radius_km"], "from": r["from"], "to": r["to"],
            "airports": r["airports"][:MAX_ROWS], "airports_total": len(r["airports"]), "cancelled": cancelled,
            "cancelled_total": len(r["cancelled"]),
            "evidence": {"cypher": ["queries/airport_centre.cypher", "queries/blast_radius.cypher"]}}


def _lookup(db, args):
    carrier, number = _split_flight(args)
    graph.require_date(db, args["date"])
    if carrier is None:
        rows = [r for _, _, r in _under_every_carrier(db, number, args["date"])]
    else:
        rows = graph.lookup(db, carrier, number, args["date"])
    out = {"legs": rows[:MAX_ROWS], "legs_total": len(rows), "evidence": {"cypher": "queries/flight_lookup.cypher"}}
    if carrier and not rows:
        rows = graph.lookup_marketed(db, carrier, number, args["date"])
        out = {"legs": rows[:MAX_ROWS], "legs_total": len(rows),
               "evidence": {"cypher": "queries/flight_lookup_marketed.cypher"}}
        if rows:
            out["marketed_as"] = {"flight": f"{carrier}{int(number)}", "operated_as": sorted({r["operating"] for r in rows})}
    return out


def _at_risk(db, args):
    raise ToolError({"available": False, "at": args.get("at"),
                     "error": "at_risk needs the trained gbm5_g2ap model (Amendment 2), which is not included in this "
                              "rebuild, so no ranking can be given. Use why_late, blast_radius, origins_at or "
                              "worst_root instead."})


def _origins(db, args):
    from tailchain import origins
    r = origins.origins_at(db, args["airport"], str(args["date"]))
    legs = r["legs"]
    return {**r, "by_root_airport": r["by_root_airport"][:MAX_ROWS], "legs": legs[:MAX_ROWS], "legs_total": len(legs),
            "evidence": {"cypher": ["queries/origins_population.cypher", "queries/why_late.cypher"],
                         "rule": HARD_RULE}}


def _worst(db, args):
    from tailchain import origins
    airports = args.get("airports")
    if isinstance(airports, str):
        airports = [a for a in re.split(r"[,\s]+", airports) if a]
    r = origins.worst_root(db, str(args["date"]), airports=airports or None, centre=args.get("centre"),
                           radius_km=float(args.get("radius_km") or 300))
    roots = r["roots"]
    return {**r, "roots": roots[:MAX_ROWS], "roots_total": len(roots),
            "evidence": {"cypher": ["queries/origins_population.cypher", "queries/why_late.cypher"], "rule": HARD_RULE}}


VERDICTS = ("controllable", "not_controllable", "untraceable")


def _verdicts(rows):
    n = {v: sum(1 for r in rows if r["verdict"] == v) for v in VERDICTS}
    return {v: c for v, c in n.items() if c}


def _vtext(v):
    return ", ".join(f"{c} {k}" for k, c in v.items())


def _group(by, key, rows, limit):
    return {"by": by, "key": key, "total": len(rows), "verdicts": _verdicts(rows),
            "decisions": [{k: r[k] for k in ("decision_id", "leg_id", "verdict", "cause", "root_leg_id", "root_airport",
                                             "hops_back", "at")} for r in rows[:limit]]}


def precedent_groups(decision, rows, limit, asked=()):
    """The groups of the precedents answer from the statement's rows (root_airport, advisory, tail) plus the Python-side
    same_cause, in the documented order."""
    groups = []
    if asked:
        groups.append(_group("you_asked", f"{len(asked)} earlier", list(asked), limit))
    airport = decision.get("root_airport")
    by_root = [r for r in rows if r["by"] == "root_airport"]
    if airport:
        groups.append(_group("root_airport", airport, by_root, limit))
        key = f"{decision['cause']} at {airport}"
        groups.append(_group("same_cause", key, [r for r in by_root if r["cause"] == decision["cause"]], limit))
    for c in decision.get("cites") or []:
        groups.append(_group("advisory", c["advisory"], [r for r in rows if r["by"] == "advisory"
                                                        and r["key"] == c["advisory"]], limit))
    if decision.get("tail"):
        groups.append(_group("tail", decision["tail"], [r for r in rows if r["by"] == "tail"], limit))
    return groups


def precedents_summary(decision, groups):
    parts = []
    for g in groups:
        if g["by"] == "you_asked" or not g["total"]:
            continue
        what = {"root_airport": f"rooted at {g['key']}", "same_cause": g["key"],
                "advisory": f"citing FAA program {g['key']}", "tail": f"about {g['key']}'s earlier flights"}[g["by"]]
        parts.append(f"{g['total']} {what} ({_vtext(g['verdicts'])})")
    text = (f"Decided before {decision['decision_id']} ({decision['verdict']}): " + "; ".join(parts) + "." if parts else
            f"Decided before {decision['decision_id']} ({decision['verdict']}): no earlier decision shares its root "
            f"airport, an FAA program it cites or its aircraft.")
    asked = next((g for g in groups if g["by"] == "you_asked"), None)
    if asked and asked["total"]:
        text = f"You asked about this before: {asked['total']} ({_vtext(asked['verdicts'])}). " + text
    return text


def _precedents(db, args):
    leg_id = _leg_of(db, args)
    limit = min(max(int(args.get("limit") or 5), 1), 50)
    if not graph.run(db, "decision", {"id": leg_id}):
        if not graph.run_text(db, "MATCH (d:Decision) RETURN d.id AS id LIMIT 1"):
            raise ToolError({"found": False, "error": "this store holds no Decision nodes: run `tailchain decisions "
                             "--store <it>`, or ask bundles/demo.rl, which holds them"})
        leg = graph.path_of(db, leg_id)
        if not leg or leg[0]["leg_id"] is None:
            raise ToolError({"found": False, "error": f"no leg {leg_id} in this store"})
        a = leg[0]
        if a["arr_delay"] is None and not a["cancelled"]:
            raise ToolError({"found": True, "error": f"{leg_id} has no arrival delay (diverted: BTS records no "
                                                     f"arrival), so TailChain decided nothing about it"})
        raise ToolError({"found": True, "error": f"{leg_id} arrived {a['arr_delay']:+d} min: not late, so TailChain "
                                                 f"decided nothing about it (it decides legs 15+ min late or "
                                                 f"cancelled)"})
    d = graph.run(db, "decision", {"id": leg_id})[0]
    d = {k: d[k] for k in ("decision_id", "verdict", "cause", "root_leg_id", "root_airport", "hops_back", "at", "via",
                           "cites", "derived", "method", "query_hash", "computed_at")} | {"tail": d["tail"]}
    rows = graph.run(db, "precedents", {"id": leg_id})
    asked = []
    memory = _session.get("memory")
    if memory:
        from tailchain import memory as mem
        asked = mem.asked(memory, leg_id)
    groups = precedent_groups(d, rows, limit, asked)
    return {"found": True, "leg_id": leg_id, "decision": d, "groups": groups,
            "summary": precedents_summary(d, groups),
            "evidence": {"cypher": ["queries/decision.cypher", "queries/precedents.cypher"],
                         "derived": "Decision nodes are TailChain's own verdicts (tailchain/decisions.py), not BTS data"}}


def _record(db, args):
    from tailchain import memory as mem
    leg = _leg_of(db, args)
    if not graph.why(db, leg)["found"]:  # never write a Decision about a leg that is not in the public store
        raise ToolError({"error": f"record_decision: no leg {leg} in this store; nothing was written"})
    return mem.record(db, _session["memory"], leg, str(args.get("by") or "agent"), args.get("trip"), _why, args)


HANDLERS = {"why_late": _why, "blast_radius": _blast, "flight_lookup": _lookup,
            "origins_at": _origins, "worst_root": _worst, "precedents": _precedents, "record_decision": _record}
HANDLERS["search_context"] = lambda db, args: _search_mod.mcp_handler(db, args)
HANDLERS["similar_delays"] = _similar_mod.mcp_handler
from tailchain.ledger_mcp import HANDLERS as _LEDGER_HANDLERS  # noqa: E402
HANDLERS.update(_LEDGER_HANDLERS)
HANDLERS["what_if_on_time"] = _cf.mcp_handler
HANDLERS["knock_on_alerts"] = _live.mcp_handler


def _tools_for(protocol):               # tools/list: outputSchema only from 2025-06-18 on; write tools only with memory
    tools = TOOLS + (WRITE_TOOLS if _session.get("memory") else []) + (LEDGER_TOOLS if _session.get("ledger") else [])
    return tools if protocol >= STRUCTURED else [{k: v for k, v in t.items() if k != "outputSchema"} for t in tools]


def _result(req_id, result): return {"jsonrpc": "2.0", "id": req_id, "result": result}  # noqa: E704
def _error(req_id, code, message): return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}  # noqa: E704,E501


def handle(msg, db=None):
    """One JSON-RPC message in, one response out (None for notifications). db=None routes each tool call to the
    store for its date (_route); otherwise every call uses `db`."""
    if not isinstance(msg, dict):
        return _error(None, -32600, "invalid request")
    req_id, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if req_id is None:  # notification (e.g. notifications/initialized): never answered
        return None
    if not isinstance(params, dict):
        return _error(req_id, -32602, "invalid params: params must be an object")
    if method == "initialize":
        asked = params.get("protocolVersion")
        _session["protocol"] = asked if asked in PROTOCOLS else PROTOCOL
        return _result(req_id, {"protocolVersion": _session["protocol"], "capabilities": {"tools": {}},
                                "serverInfo": {"name": "tailchain", "version": VERSION}, "instructions": INSTRUCTIONS})
    if method == "ping":
        return _result(req_id, {})
    if method == "tools/list":
        return _result(req_id, {"tools": _tools_for(_session["protocol"])})
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if not isinstance(name, str):
            return _error(req_id, -32602, "invalid params: name must be a string")
        fn = HANDLERS.get(name)
        if fn is None or (name in {t["name"] for t in WRITE_TOOLS} and not _session.get("memory")):
            return _error(req_id, -32602, f"unknown tool {name}" + (": it writes, so it is listed only when the server "
                                                                    "runs with --memory DIR" if fn else ""))
        if name in {t["name"] for t in LEDGER_TOOLS} and not _session.get("ledger"):
            return _error(req_id, -32602, f"unknown tool {name}: it is listed only when the server runs with --ledger DIR")
        bad = arg_error(name, args)
        if bad:  # missing or invalid arguments: an isError result, like the bare-number case, not a protocol error
            return _result(req_id, {"content": [{"type": "text", "text": json.dumps({"error": bad})}], "isError": True})
        try:
            target = db if db is not None else _route(args)
            try:
                payload, is_error = fn(target, args), False
            except ToolError as e:
                payload, is_error = e.payload, True
            except graph.NoCoverage as e:  # a date outside the store: the CLI's coverage error, in-band
                payload, is_error = {"error": str(e)}, True
            if isinstance(payload, dict):
                payload["store"] = getattr(target, "tailchain_store", None) or getattr(target, "path", None)
                if "marketed_as" in payload:  # appended after store, so the existing keys keep their order
                    payload["marketed_as"] = payload.pop("marketed_as")
        except Exception as e:  # tool-level failure (timeout, bad input): report in-band, keep serving
            payload, is_error = {"error": f"{type(e).__name__}: {e}"}, True
        text = json.dumps(payload, default=str)
        result = {"content": [{"type": "text", "text": text}], "isError": is_error}
        if not is_error and isinstance(payload, dict) and _session["protocol"] >= STRUCTURED:
            result["structuredContent"] = json.loads(text)  # the same JSON as the text block, as the spec recommends
        return _result(req_id, result)
    return _error(req_id, -32601, f"method not found: {method}")


def serve(store=None, stdin=None, stdout=None, memory=None, ledger=None):
    """Serve stdio. store=None routes every call by its date; a path binds that one store. memory: a private store
    (a directory) that record_decision writes and precedents reads (tailchain/memory.py)."""
    _session["memory"] = memory
    _session["ledger"] = ledger  # the Judgment Ledger (a directory store) its tools write; tailchain/ledger.py
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout

    def loop(db):
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                resp = handle(msg, db)
            except json.JSONDecodeError as e:
                resp = _error(None, -32700, f"parse error: {e}")
            if resp is not None:
                stdout.write(json.dumps(resp, default=str) + "\n")
                stdout.flush()

    if store:
        db = graph.open_store(store)
        db.tailchain_store = db.path
        try:
            loop(db)
        finally:
            db.close()
    else:
        try:
            loop(None)
        finally:
            close_routed()
    return 0
