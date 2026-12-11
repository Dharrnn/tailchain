"""The Judgment Ledger's MCP tools (listed only with `tailchain mcp --ledger DIR`), its summary and `ledger show`.

The server's identity comes from its environment, not from the agent: TAILCHAIN_LEDGER_BY (who writes) and
TAILCHAIN_LEDGER_MODEL (which model), set in each agent's MCP config. An agent cannot write as another agent."""
from __future__ import annotations

import os
from collections import Counter, defaultdict

from tailchain import graph, ledger

_DECISION_ID = {"type": "string", "pattern": r"^why:\d{4}-\d{2}-\d{2}:[A-Za-z0-9]{2}:\d{1,4}:[A-Za-z]{3}$",
                "description": "Decision id why:<leg id>, e.g. why:2026-09-21:WN:2349:LAX (from open_judgments)"}
_BY = {"type": "string", "description": "who is judging; only when the server has no TAILCHAIN_LEDGER_BY (then "
                                        "required). A server started for one agent always writes as that agent."}

TOOLS = [
    {"name": "open_judgments",
     "description": "Claim the next Decision TailChain could not settle (needs_judgment: its two root rules disagree, or "
                    "the data cannot tell) from the shared ledger, oldest first, with a lease so no other agent works on "
                    "it at the same time (expires after 10 min; an expired lease can be claimed again). Returns per "
                    "claimed Decision: TailChain's verdict, the root each rule finds (soft slack-aware = TailChain's "
                    "verdict; hard bts-codes-v1) with the verdict each implies, where an untraced walk stops, the "
                    "summary, and the path back along the aircraft with BTS's own delay minutes per leg. still_open "
                    "says how many more are open to you; claimed is empty when none are. Then call record_judgment.",
     "inputSchema": {"type": "object", "properties": {
         "limit": {"type": "integer", "default": 1, "description": "Decisions to claim at once (1 to 3)"}, "by": _BY}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False}},
    {"name": "record_judgment",
     "description": "Record your Judgment on a Decision you claimed, in one transaction: a (:Judgment) ON the Decision "
                    "with your verdict, confidence (0-1), rationale and the legs you relied on (CITES_LEG {role}: root = "
                    "where you hold the delay started, chain = legs it passed through, context = anything else). "
                    "Refused, with nothing written, for an unknown decision id or leg id, or without a live lease. "
                    "Judgments are append-only: recording again on a Decision you judged writes a revision (seq + 1) "
                    "that SUPERSEDES your earlier one; repeating the same Judgment changes nothing.",
     "inputSchema": {"type": "object", "required": ["decision_id", "verdict", "confidence", "rationale"], "properties": {
         "decision_id": _DECISION_ID,
         "verdict": {"type": "string", "enum": list(ledger.VERDICTS),
                     "description": "controllable = the airline's own delay (carrier, or cancel code A); "
                                    "not_controllable = NAS, weather or security; untraceable = this data cannot tell"},
         "confidence": {"type": "number", "description": "0 to 1: how sure you are of the verdict"},
         "rationale": {"type": "string", "description": "what in the evidence decided it, quoting BTS minutes and leg "
                                                        "ids (at most 2000 characters)"},
         "legs": {"type": "array", "description": "legs you relied on: [{leg_id, role}], role root, chain or context",
                  "items": {"type": "object", "required": ["leg_id"], "properties": {
                      "leg_id": {"type": "string"}, "role": {"type": "string", "enum": list(ledger.ROLES)}}}},
         "seq": {"type": "integer", "description": "optional: the revision number you mean to write (1 for your first "
                                                   "Judgment on it); a retry with the same seq changes nothing"},
         "by": _BY}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True}},
    {"name": "ledger_summary",
     "description": "What the agents decided so far: Judgments (current, superseded), agreement between agents on the "
                    "same Decision, agreement with TailChain's own verdict and with each root rule (soft slack-aware, "
                    "hard bts-codes-v1), by TailChain's cause and by confidence bucket, per agent, and the leases.",
     "inputSchema": {"type": "object", "properties": {}},
     "annotations": {"readOnlyHint": True}},
]
NAMES = {t["name"] for t in TOOLS}


def identity(args):
    """(by, model) for a write: the server's TAILCHAIN_LEDGER_BY wins; an agent naming someone else is refused."""
    from tailchain.mcp import ToolError
    fixed = os.environ.get("TAILCHAIN_LEDGER_BY")
    asked = str(args.get("by") or "").strip() or None
    if fixed and asked and asked != fixed:
        raise ToolError({"error": f"this ledger server writes as {fixed}; it cannot write as {asked}"})
    by = fixed or asked
    if not by:
        raise ToolError({"error": "pass by (who is judging): this server has no TAILCHAIN_LEDGER_BY"})
    return by, os.environ.get("TAILCHAIN_LEDGER_MODEL") or "unknown"


# ---------------------------------------------------------------- evidence

PATH_KEYS = ("hops", "leg_id", "tail", "origin", "dest", "sched_dep_utc", "sched_arr_utc", "dep_delay", "arr_delay",
             "cancelled", "cancel_code", "late_aircraft_min", "carrier_min", "weather_min", "nas_min", "security_min",
             "bts", "passed_min", "absorbed_min")


def rule_verdicts(ans):
    """The verdict each root rule implies, from a why_late answer: soft (slack-aware) is TailChain's own; hard
    (bts-codes-v1) is CONTROL of its root's cause, untraceable without a root."""
    from tailchain import mcp
    hard = ans["rules"]["hard_root"]
    return {"soft": {"root_leg_id": (ans["root"] or {}).get("leg_id"), "cause": (ans["root"] or {}).get("cause"),
                     "verdict": ans["decision"]},
            "hard": {"root_leg_id": hard and hard["leg_id"], "cause": hard and hard["cause"],
                     "verdict": mcp.CONTROL.get(hard["cause"], "untraceable") if hard else "untraceable"}}


def evidence(db, decision_id):
    """What an agent needs to judge a Decision, read from the public store."""
    from tailchain import cli
    leg = decision_id.removeprefix("why:")
    ans = cli.why_answer(db, leg)
    d = graph.run(db, "decision", {"id": leg})
    d = d[0] if d else {}
    return {"leg_id": leg, "tailchain": {"verdict": d.get("verdict"), "cause": d.get("cause"),
                                         "confidence": d.get("confidence"), "rules_agree": d.get("rules_agree"),
                                         "end": d.get("end"), "cites": d.get("cites")},
            "rules": rule_verdicts(ans), "summary": ans["summary"], "chain": ans["chain"],
            "path": [{k: h.get(k) for k in PATH_KEYS if h.get(k) is not None or k in ("arr_delay", "cancel_code")}
                     for h in ans["path"]],
            "verify": ans["verify"]}


# ---------------------------------------------------------------- handlers

def _rel(p):
    from tailchain import cli
    return cli._rel(p)


def _ledger_path():
    from tailchain.mcp import _session
    return _session["ledger"]


def _wrap(fn):
    def run(db, args):
        from tailchain.mcp import ToolError
        try:
            return fn(db, args)
        except ledger.LedgerError as e:
            raise ToolError({"error": str(e), "written": False}) from None
    return run


@_wrap
def _open(db, args):
    by, _ = identity(args)
    limit = min(max(int(args.get("limit") or 1), 1), 3)
    got = ledger.claim(_ledger_path(), by, limit=limit)
    claimed, still = got["claimed"], got["still_open"]
    return {"by": by, "claimed": [{"decision_id": c["decision_id"], "lease": {"by": by, "until": c["until"]},
                                   "resumed": c["resumed"], "evidence": evidence(db, c["decision_id"])}
                                  for c in claimed],
            "still_open": still, "lock_wait_ms": got.get("lock_wait_ms"),
            "next": ("record_judgment for each claimed decision_id" if claimed else
                     "nothing is open to you: every Decision on the docket has its quorum of judges or a live lease"),
            "evidence_source": "queries/why_late.cypher and queries/decision.cypher on the public store"}


@_wrap
def _record(db, args):
    by, model = identity(args)
    return {**ledger.record(_ledger_path(), str(args["decision_id"]), by, model, args.get("verdict"),
                            args.get("confidence"), args.get("rationale"), args.get("legs") or [],
                            seq=args.get("seq")),
            "ledger": _rel(_ledger_path()),
            "evidence": {"cypher": ["queries/ledger_record.cypher"],
                         "transaction": "lease check, leg check and write in one transaction, committed before "
                                        "this answer"}}


@_wrap
def _summary(db, args):
    return summary(_ledger_path(), rules_db=db)


HANDLERS = {"open_judgments": _open, "record_judgment": _record, "ledger_summary": _summary}


# ---------------------------------------------------------------- summary

BUCKETS = ((0.0, 0.5), (0.5, 0.7), (0.7, 0.85), (0.85, 1.0001))


def _rate(a, n):
    return {"n": n, "agree": a, "rate": round(a / n, 3) if n else None}


def summarise(rows, rules, meta_row, claims):
    """The summary from ledger_judgments rows, each Decision's rule verdicts {decision_id: rule_verdicts}, the Meta
    row and the Claim rows. Superseded Judgments count only in the totals."""
    cur = [r for r in rows if r["current"]]
    by_dec = defaultdict(list)
    for r in cur:
        by_dec[r["decision_id"]].append(r)
    pairs = agree_pairs = 0
    unanimous = multi = 0
    for js in by_dec.values():
        if len(js) < 2:
            continue
        multi += 1
        vs = [j["verdict"] for j in js]
        unanimous += len(set(vs)) == 1
        for i in range(len(vs)):
            for k in range(i + 1, len(vs)):
                pairs += 1
                agree_pairs += vs[i] == vs[k]
    tc = sum(r["verdict"] == r["tailchain_verdict"] for r in cur)
    soft = sum(r["verdict"] == rules[r["decision_id"]]["soft"]["verdict"] for r in cur)
    hard = sum(r["verdict"] == rules[r["decision_id"]]["hard"]["verdict"] for r in cur)
    split = [r for r in cur if rules[r["decision_id"]]["soft"]["verdict"] != rules[r["decision_id"]]["hard"]["verdict"]]
    sided = Counter("soft" if r["verdict"] == rules[r["decision_id"]]["soft"]["verdict"] else
                    "hard" if r["verdict"] == rules[r["decision_id"]]["hard"]["verdict"] else "neither" for r in split)
    root_of = lambda r: next((x["leg_id"] for x in r["legs"] if x["role"] == "root"), None)  # noqa: E731
    rooted = [r for r in cur if root_of(r)]
    causes = defaultdict(lambda: [0, 0])
    for r in cur:
        c = causes[r["tailchain_cause"] or "none (untraced)"]
        c[0] += r["verdict"] == r["tailchain_verdict"]
        c[1] += 1
    buckets = []
    for lo, hi in BUCKETS:
        b = [r for r in cur if lo <= float(r["confidence"]) < hi]
        buckets.append({"confidence": f"{lo:.2f}-{min(hi, 1.0):.2f}", "n": len(b),
                        "agree_with_tailchain": sum(r["verdict"] == r["tailchain_verdict"] for r in b)})
    agents = {}
    for by in sorted({r["by"] for r in rows}):
        mine = [r for r in cur if r["by"] == by]
        agents[by] = {"model": next(r["model"] for r in rows if r["by"] == by), "current": len(mine),
                      "superseded": sum(1 for r in rows if r["by"] == by and not r["current"]),
                      "verdicts": dict(Counter(r["verdict"] for r in mine)),
                      "mean_confidence": round(sum(float(r["confidence"]) for r in mine) / len(mine), 3) if mine else None,
                      "agree_with_tailchain": sum(r["verdict"] == r["tailchain_verdict"] for r in mine)}
    return {
        "commits": meta_row["commits"], "quorum": meta_row["quorum"],
        "docket": len(meta_row["docket"]) if meta_row["docket"] else None, "source": meta_row["source"],
        "judgments": {"total": len(rows), "current": len(cur), "superseded": len(rows) - len(cur),
                      "decisions_judged": len(by_dec)},
        "verdicts": dict(Counter(r["verdict"] for r in cur)),
        "between_agents": {"decisions_with_2_or_more": multi, "unanimous": unanimous, **_rate(agree_pairs, pairs),
                           "counted_as": "pairs of current Judgments by different agents on the same Decision"},
        "with_tailchain": _rate(tc, len(cur)),
        "with_rules": {"soft_slack_aware": _rate(soft, len(cur)), "hard_bts_codes_v1": _rate(hard, len(cur)),
                       "where_rule_verdicts_differ": {"judgments": len(split), **{k: sided.get(k, 0) for k in
                                                                                  ("soft", "hard", "neither")}},
                       "root_leg": {"judgments_naming_a_root": len(rooted),
                                    "soft": sum(root_of(r) == rules[r["decision_id"]]["soft"]["root_leg_id"]
                                                for r in rooted),
                                    "hard": sum(root_of(r) == rules[r["decision_id"]]["hard"]["root_leg_id"]
                                                for r in rooted)}},
        "by_tailchain_cause": {k: {"n": v[1], "agree_with_tailchain": v[0]} for k, v in sorted(causes.items())},
        "by_confidence": buckets,
        "agents": agents,
        "claims": claims,
    }


def summary(path, rules_db=None):
    db = ledger.open_read(path)
    try:
        m = ledger.meta(db)
        rows = ledger.judgments(db)
        claims = graph.run_text(db, """MATCH (c:Claim) RETURN count(c) AS total,
            sum(CASE WHEN c.released_at IS NOT NULL THEN 1 ELSE 0 END) AS released,
            sum(CASE WHEN c.released_at IS NULL AND c.until > $now THEN 1 ELSE 0 END) AS live,
            sum(CASE WHEN c.released_at IS NULL AND c.until <= $now THEN 1 ELSE 0 END) AS expired,
            sum(c.taken) AS taken""", {"now": ledger.now_iso()})[0]
        rules = {}
        from tailchain import cli
        for dec in sorted({r["decision_id"] for r in rows}):
            rules[dec] = rule_verdicts(cli.why_answer(rules_db or db, dec.removeprefix("why:")))
        return summarise(rows, rules, m, claims)
    finally:
        db.close()


# ---------------------------------------------------------------- show

def show(path, leg_id):
    """`tailchain ledger show <leg id>`: TailChain's Decision on the leg and every Judgment on it, in seq order."""
    db = ledger.open_read(path)
    try:
        ledger.meta(db)
        d = graph.run(db, "decision", {"id": leg_id})
        rows = ledger.judgments(db, leg_id)
    finally:
        db.close()
    if not d:
        return None, f"no Decision about {leg_id} in {path} (TailChain decides legs 15+ min late or cancelled)"
    d = d[0]
    lines = [f"{d['decision_id']}: TailChain decided {d['verdict']} (cause {d['cause'] or 'none'}, confidence "
             f"{d['confidence']}, rules {'agree' if d['rules_agree'] else 'disagree'}"
             + (", needs judgment" if d["needs_judgment"] else "") + ")"]
    if not rows:
        lines.append("  no Judgments yet")
    for r in sorted(rows, key=lambda r: (r["seq"], r["commit"])):
        tag = "" if r["current"] else " [superseded]"
        sup = f", supersedes {r['supersedes']}" if r["supersedes"] else ""
        lines.append(f"  #{r['seq']} {r['by']} ({r['model']}) at {r['at']}, commit {r['commit']}{sup}{tag}: "
                     f"{r['verdict']}, confidence {float(r['confidence']):.2f}")
        lines.append(f"      {r['rationale']}")
        if r["legs"]:
            lines.append("      cites " + ", ".join(f"{x['leg_id']} ({x['role']})" for x in
                                                    sorted(r["legs"], key=lambda x: (x["role"], x["leg_id"]))))
    return {"decision": d, "judgments": rows}, "\n".join(lines)
