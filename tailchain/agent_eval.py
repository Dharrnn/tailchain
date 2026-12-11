"""Agent before/after eval: does walking the Relate graph make an agent more reliable on "was it the airline's own
delay?" than a flight-status record alone? See docs/agent-eval.md.

  python -m tailchain.agent_eval sample            # print the 24 legs and their gold
  python -m tailchain.agent_eval run [--cap 14]    # 48 `claude -p` runs, transcripts saved (needs the claude CLI)
  python -m tailchain.agent_eval grade             # transcripts -> results/agent_eval_before_after.json (no key)
  python -m tailchain.agent_eval render LEG_ID ARM # one transcript as Markdown (no session metadata)

Gold is the independent hard rule bts-codes-v1 (graph.bts_rule_root -> mcp.root_cause -> mcp.CONTROL), not the
slack-aware walk the TailChain tool leads with; the slack-aware verdict is recorded for reference only."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tailchain import graph, mcp

ROOT = graph.ROOT
STORE = ROOT / "bundles" / "demo.rl"
RUNS = ROOT / "results" / "agent_eval_runs"
OUT = ROOT / "results" / "agent_eval_before_after.json"
N, MODEL = 24, "sonnet"
ANSWERS = ("CONTROLLABLE", "NOT_CONTROLLABLE", "CANNOT_TELL")
GOLD_TO_ANSWER = {"controllable": "CONTROLLABLE", "not_controllable": "NOT_CONTROLLABLE", "untraceable": "CANNOT_TELL"}
ARMS = {"A": {"name": "flight record only", "server": "flat",
              "tools": ["mcp__flat__flight_record"]},
        "B": {"name": "TailChain graph", "server": "tailchain",
              "tools": [f"mcp__tailchain__{t}" for t in
                        ("why_late", "flight_lookup", "precedents", "blast_radius", "origins_at", "worst_root")]}}
QUERY = ("MATCH (l:Leg) WHERE l.date >= date('2026-09-19') AND l.date <= date('2026-09-22') AND l.arr_delay >= 60 "
         "AND l.late_aircraft_min >= 15 AND NOT l.cancelled RETURN l.id AS id, l.date AS date, l.carrier AS carrier, "
         "l.flight AS flight, l.origin AS origin, l.dest AS dest, l.arr_delay AS arr_delay")


def gold_for(db, leg_id):
    """(gold answer, hard root leg id, slack-aware answer) for one leg."""
    res = graph.why(db, leg_id)
    anchor = res["path"][0]
    hard = graph.bts_rule_root(res["path"]) or mcp._own_root(anchor)
    gold = mcp.CONTROL.get(mcp.root_cause(hard)[0], "untraceable") if hard else "untraceable"
    soft = mcp.decision_chain(res)["decision"]
    return GOLD_TO_ANSWER[gold], hard and hard["leg_id"], GOLD_TO_ANSWER.get(soft, soft.upper())


def sample():
    db = graph.open_store(STORE)
    try:
        rows = sorted(graph.run_text(db, QUERY, {}), key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())[:N]
        return [{**r, **dict(zip(("gold", "gold_root", "tailchain_verdict"), gold_for(db, r["id"])))} for r in rows]
    finally:
        db.close()


def prompt_for(leg):
    return (f"My flight {leg['carrier']}{leg['flight']} from {leg['origin']} to {leg['dest']} on {leg['date']} was "
            f"{leg['arr_delay']} min late and the airline said 'late aircraft'. Was it the airline's own delay? "
            f"Answer with exactly one word on the last line: CONTROLLABLE, NOT_CONTROLLABLE, or CANNOT_TELL.")


def _config(arm, tmp):
    py = str(ROOT / ".venv" / "bin" / "python")
    args = {"A": ["-m", "tailchain.flat_mcp", str(STORE)],
            "B": ["-m", "tailchain.cli", "mcp", "--store", str(STORE)]}[arm]
    path = Path(tmp) / f"mcp-{arm}.json"
    path.write_text(json.dumps({"mcpServers": {ARMS[arm]["server"]: {"command": py, "args": args,
                                                                      "env": {"PYTHONPATH": str(ROOT)}}}}))
    return path


def _transcript(leg_id, arm):
    return RUNS / arm / (leg_id.replace(":", "_") + ".jsonl")


def run_one(leg, arm, cfg, cwd):
    out = _transcript(leg["id"], arm)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["claude", "-p", prompt_for(leg), "--model", MODEL, "--mcp-config", str(cfg), "--strict-mcp-config",
           "--allowedTools", *ARMS[arm]["tools"], "--tools", "", "--setting-sources", "",
           "--disable-slash-commands", "--no-session-persistence", "--max-budget-usd", "0.60",
           "--output-format", "stream-json", "--verbose"]
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=420)
        out.write_text(p.stdout)
    except subprocess.TimeoutExpired:
        out.write_text("")


def parse(path):
    """(final word or None, cost, turns, tool calls) from a saved stream-json transcript; no key needed."""
    cost = turns = 0
    calls, text = [], ""
    for line in path.read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            calls += [c["name"] for c in e["message"]["content"] if c["type"] == "tool_use"]
        elif e.get("type") == "result":
            cost, turns, text = e.get("total_cost_usd") or 0, e.get("num_turns"), e.get("result") or ""
    lines = [l for l in text.strip().splitlines() if l.strip()]
    word = re.sub(r"[^A-Za-z_]", "", lines[-1]).upper() if lines else ""
    return (word if word in ANSWERS else None), cost, turns, calls


def _spent():
    return sum(parse(p)[1] for p in RUNS.glob("*/*.jsonl"))


def run(cap):
    legs = sample()
    (RUNS).mkdir(parents=True, exist_ok=True)
    (RUNS / "sample.json").write_text(json.dumps(legs, indent=1))
    tmp = tempfile.mkdtemp(prefix="agent_eval_")
    cfgs = {a: _config(a, tmp) for a in ARMS}
    todo = [(l, a) for l in legs for a in "AB" if not _transcript(l["id"], a).exists()
            or not parse(_transcript(l["id"], a))[2]]
    lock, stop = threading.Lock(), threading.Event()

    def job(t):
        leg, arm = t
        with lock:
            if stop.is_set() or _spent() > cap:
                stop.set()
                return
        run_one(leg, arm, cfgs[arm], tmp)
        print(f"{leg['id']} {arm} -> {parse(_transcript(leg['id'], arm))[0]} (gold {leg['gold']})", flush=True)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(job, todo))
    print(f"spent ${_spent():.2f}" + ("  STOPPED at cap" if stop.is_set() else ""))


def grade():
    legs = json.loads((RUNS / "sample.json").read_text()) if (RUNS / "sample.json").exists() else sample()
    rows, total = [], 0.0
    for l in legs:
        row = {**l, "arms": {}}
        for a in "AB":
            p = _transcript(l["id"], a)
            word, cost, turns, calls = parse(p) if p.exists() else (None, 0, 0, [])
            total += cost
            row["arms"][a] = {"answer": word, "correct": word == l["gold"], "cost_usd": round(cost, 4), "turns": turns,
                              "tool_calls": [c.split("__")[-1] for c in calls]}
        rows.append(row)
    summary = {"n": len(rows), "model": MODEL, "gold_rule": mcp.HARD_RULE, "total_cost_usd": round(total, 2)}
    for a in "AB":
        ans = [r["arms"][a]["answer"] for r in rows]
        summary[a] = {"name": ARMS[a]["name"], "correct": sum(r["arms"][a]["correct"] for r in rows),
                      "accuracy": round(sum(r["arms"][a]["correct"] for r in rows) / len(rows), 3),
                      "cannot_tell": ans.count("CANNOT_TELL"), "no_valid_answer": ans.count(None),
                      "cost_usd": round(sum(r["arms"][a]["cost_usd"] for r in rows), 2),
                      "confusion": {g: {x: sum(1 for r in rows if r["gold"] == g and r["arms"][a]["answer"] == x)
                                        for x in (*ANSWERS, None)} for g in ANSWERS},
                      "guessed_wrong": sum(1 for r in rows if r["arms"][a]["answer"] not in (None, "CANNOT_TELL")
                                           and not r["arms"][a]["correct"])}
    summary["gold_counts"] = {g: sum(1 for r in rows if r["gold"] == g) for g in ANSWERS}
    summary["flips"] = {"both_right": sum(r["arms"]["A"]["correct"] and r["arms"]["B"]["correct"] for r in rows),
                        "only_B_right": sum(not r["arms"]["A"]["correct"] and r["arms"]["B"]["correct"] for r in rows),
                        "only_A_right": sum(r["arms"]["A"]["correct"] and not r["arms"]["B"]["correct"] for r in rows),
                        "both_wrong": sum(not r["arms"]["A"]["correct"] and not r["arms"]["B"]["correct"] for r in rows)}
    summary["tailchain_verdict_matches_gold"] = sum(r["tailchain_verdict"] == r["gold"] for r in rows)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"summary": summary, "legs": rows}, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


def render(leg_id, arm):
    """Markdown of one run: question, tool calls and results, final answer; no session metadata."""
    legs = {l["id"]: l for l in json.loads((RUNS / "sample.json").read_text())}
    leg = legs[leg_id]
    calls, out = {}, [f"**Question:** {prompt_for(leg)}\n"]
    for line in _transcript(leg_id, arm).read_text().splitlines():
        e = json.loads(line)
        if e.get("type") == "assistant":
            for c in e["message"]["content"]:
                if c["type"] == "tool_use":
                    name = c["name"].split("__")[-1]
                    calls[c["id"]] = name
                    out.append(f"**Tool call:** `{name}` `{json.dumps(c['input'])}`\n")
                elif c["type"] == "text" and c["text"].strip():
                    out.append("**Answer:**\n\n" + c["text"].strip() + "\n")
        elif e.get("type") == "user":
            for c in e["message"].get("content", []):
                if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                    body = c["content"][0]["text"] if isinstance(c["content"], list) else c["content"]
                    try:
                        body = json.dumps(json.loads(body), indent=1, ensure_ascii=False)
                    except (ValueError, TypeError):
                        pass
                    if len(body) > 2500:
                        body = body[:2500] + "\n... (truncated here; the full result is the tool's JSON)"
                    out.append(f"<details><summary>Result of <code>{calls[c['tool_use_id']]}</code></summary>\n\n"
                               f"```json\n{body}\n```\n</details>\n")
    word, cost, turns, _ = parse(_transcript(leg_id, arm))
    out.append(f"_Arm {arm} ({ARMS[arm]['name']}), {MODEL}, {turns} turns, ${cost:.2f}. Final word: {word}. "
               f"Gold ({mcp.HARD_RULE}): {leg['gold']}. TailChain's slack-aware verdict: {leg['tailchain_verdict']}._\n")
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="agent_eval")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sample")
    r = sub.add_parser("run")
    r.add_argument("--cap", type=float, default=14.0)
    sub.add_parser("grade")
    d = sub.add_parser("render")
    d.add_argument("leg_id")
    d.add_argument("arm", choices=list(ARMS))
    a = p.parse_args(argv)
    if a.cmd == "sample":
        for l in sample():
            print(l["id"], l["arr_delay"], "gold", l["gold"], "tailchain", l["tailchain_verdict"])
    elif a.cmd == "run":
        run(a.cap)
    elif a.cmd == "grade":
        grade()
    else:
        print(render(a.leg_id, a.arm))
    return 0


if __name__ == "__main__":
    sys.exit(main())
