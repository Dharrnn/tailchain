"""TailChain's answer to "why was it late?" and the MCP server (replicate/05 §7, 07 §2).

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
    out["summary"] = f"{name} {what}; it started {where}: {started}, {verdict}{more}."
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
