"""The Judgment Ledger, for real: three Claude Code agents adjudicate TailChain's open Decisions in one shared ledger.

  PYTHONPATH=. .venv/bin/python demo/ledger_run.py init       # stores/ledger: 12 Decisions of 2026-09-21, quorum 2
  PYTHONPATH=. .venv/bin/python demo/ledger_run.py run [N]    # N agents (default 3) at once, `claude -p --model sonnet`
  PYTHONPATH=. .venv/bin/python demo/ledger_run.py report     # demo/ledger-runs/*.md and results/ledger_summary.json

Each agent gets its own MCP server (`tailchain mcp --store bundles/demo.rl --ledger stores/ledger`) whose environment
fixes who it writes as (TAILCHAIN_LEDGER_BY) and its model, and may call only the TailChain tools. Raw stream-json goes
to stores/ledger-run/ (not committed); the rendered transcripts drop the session metadata (demo/render_run.py)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "demo"))

from tailchain import graph, ledger, ledger_mcp  # noqa: E402

LEDGER = Path(os.environ.get("LEDGER_DIR") or ROOT / "stores" / "ledger")       # override only for a smoke test
RAW = Path(os.environ.get("LEDGER_RAW") or ROOT / "stores" / "ledger-run")
OUT = ROOT / "demo" / "ledger-runs"
SUMMARY = ROOT / "results" / "ledger_summary.json"
MODEL = "sonnet"
DATE, SAMPLE, QUORUM = "2026-09-21", 12, 2
PER_AGENT = int(os.environ.get("LEDGER_PER_AGENT") or 8)
AGENTS = ("agent-a", "agent-b", "agent-c")
READ = ("why_late", "precedents", "flight_lookup", "blast_radius", "origins_at", "worst_root")
WRITE = ("open_judgments", "record_judgment", "ledger_summary")
SERVER = "tailchain mcp --store bundles/demo.rl --ledger stores/ledger"


def prompt(by):
    return (f"You are {by}, one of three agents adjudicating, in a shared Judgment Ledger, the flight delays TailChain "
            f"could not settle on its own. TailChain traces a late flight back along its aircraft to the leg where "
            f"the delay started, by two rules: the soft slack-aware rule (TailChain's verdict; a scheduled turn can "
            f"absorb an inbound delay) and the hard bts-codes-v1 rule (follows BTS's late-aircraft codes back). These "
            f"Decisions are flagged needs_judgment: the rules disagree, or the walk stops before a cause.\n\n"
            f"Repeat up to {PER_AGENT} times: call open_judgments (limit 1); if claimed is empty, stop. For the "
            f"claimed Decision, read its evidence (both rules' roots and verdicts, the path with BTS's own delay "
            f"minutes per leg, where an untraced walk stops); call why_late or precedents only if you need more. "
            f"Decide: controllable (the airline's own delay: carrier, or cancel code A), not_controllable (NAS, "
            f"weather or security) or untraceable (this data cannot tell). Then call record_judgment with "
            f"decision_id, verdict, confidence (0 to 1; lower it when the evidence is thin), a rationale of 2 to 4 "
            f"sentences quoting BTS minutes and leg ids, and legs: the leg you hold the delay started on (role root), "
            f"legs it passed through (role chain), others you relied on (role context). You may disagree with "
            f"TailChain and with either rule; say why.\n\n"
            f"Finally call ledger_summary and end with three lines: how many you judged, how often you agreed with "
            f"TailChain, and the case you were least sure of.")


def init():
    r = ledger.init(ledger.DEFAULT_FROM, LEDGER, quorum=QUORUM, n=SAMPLE, date=DATE)
    print(json.dumps(r, indent=1))


def _config(by):
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"mcp-{by}.json"
    path.write_text(json.dumps({"mcpServers": {"tailchain": {
        "command": str(ROOT / ".venv" / "bin" / "python"),
        "args": ["-m", "tailchain.cli", "mcp", "--store", str(ROOT / "bundles" / "demo.rl"), "--ledger", str(LEDGER)],
        "env": {"PYTHONPATH": str(ROOT), "RELATE_TELEMETRY": "off", "TAILCHAIN_LEDGER_BY": by,
                "TAILCHAIN_LEDGER_MODEL": f"claude {MODEL} (Claude Code -p)"}}}}, indent=1))
    return path


def run_one(by, budget):
    cmd = ["claude", "-p", prompt(by), "--model", MODEL, "--mcp-config", str(_config(by)), "--strict-mcp-config",
           "--allowedTools", *[f"mcp__tailchain__{t}" for t in READ + WRITE], "--tools", "",
           "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence",
           "--max-budget-usd", str(budget), "--output-format", "stream-json", "--verbose"]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=3600)
    (RAW / f"{by}.jsonl").write_text(p.stdout)
    if p.returncode:
        (RAW / f"{by}.stderr").write_text(p.stderr)


def run(n=3, budget=4.0):
    if not LEDGER.exists():
        raise SystemExit("no stores/ledger: run `demo/ledger_run.py init` first")
    threads = [threading.Thread(target=run_one, args=(by, budget)) for by in AGENTS[:n]]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    for by in AGENTS[:n]:
        print(by, _cost(RAW / f"{by}.jsonl"))


def lock_waits(paths):
    """Every lock_wait_ms the ledger tools reported in the raw transcripts: how long a writer waited for the lock."""
    waits = []
    for p in paths:
        for line in p.read_text().splitlines():
            e = json.loads(line)
            if e.get("type") != "user":
                continue
            for c in e["message"].get("content", []):
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    body = c["content"][0]["text"] if isinstance(c.get("content"), list) else c.get("content")
                    try:
                        w = json.loads(body).get("lock_wait_ms")
                    except (ValueError, KeyError, AttributeError):
                        continue
                    if w is not None:
                        waits.append(w)
    return {"writes": len(waits), "waited": sum(1 for w in waits if w > 0), "max_ms": max(waits, default=None),
            "mean_ms": round(sum(waits) / len(waits)) if waits else None}


def _cost(path):
    for line in path.read_text().splitlines():
        e = json.loads(line)
        if e.get("type") == "result":
            return {"cost_usd": round(e.get("total_cost_usd") or 0, 2), "turns": e.get("num_turns")}
    return {"cost_usd": None, "turns": None}


def report():
    from render_run import render
    OUT.mkdir(parents=True, exist_ok=True)
    runs = {}
    for by in AGENTS:
        raw = RAW / f"{by}.jsonl"
        if not raw.exists():
            continue
        md = render(raw, prompt(by), MODEL, server=SERVER, max_chars=6000).replace(f"{ROOT}/", "")  # no local paths
        (OUT / f"{by}.md").write_text(f"# Judgment Ledger run: {by}\n\n{md}")
        runs[by] = _cost(raw)
    s = ledger_mcp.summary(LEDGER)
    db = ledger.open_read(LEDGER)
    try:
        rows = ledger.judgments(db)
    finally:
        db.close()
    s["examples"] = examples(rows)
    s["runs"] = {"agents": runs, "total_cost_usd": round(sum(r["cost_usd"] or 0 for r in runs.values()), 2),
                 "model": MODEL, "how": "demo/ledger_run.py: concurrent `claude -p` agents, one MCP server each",
                 "writer_lock": lock_waits([RAW / f"{by}.jsonl" for by in runs])}
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(s, indent=1, default=str) + "\n")
    print(json.dumps({k: s[k] for k in ("judgments", "between_agents", "with_tailchain", "with_rules", "runs")},
                     indent=1))


def examples(rows, n=3):
    """Three current Judgments to read: a disagreement between agents (when there is one), the most confident
    disagreement with TailChain and agreement with it, then the least confident; each with its rationale."""
    cur = [r for r in rows if r["current"]]
    by_dec = {}
    for r in cur:
        by_dec.setdefault(r["decision_id"], []).append(r)
    picks = []
    split = [js for js in by_dec.values() if len({j["verdict"] for j in js}) > 1]
    if split:
        picks.append(("agents disagree", split[0][0]))
    against = [r for r in cur if r["verdict"] != r["tailchain_verdict"] and all(r is not p for _, p in picks)]
    if against:
        picks.append(("disagrees with TailChain", max(against, key=lambda r: float(r["confidence"]))))
    agree = [r for r in cur if r["verdict"] == r["tailchain_verdict"] and all(r is not p for _, p in picks)]
    if agree:
        picks.append(("agrees with TailChain", max(agree, key=lambda r: float(r["confidence"]))))
    unsure = [r for r in cur if all(r["decision_id"] != p["decision_id"] for _, p in picks)]
    if len(picks) < n and unsure:
        picks.append(("least confident", min(unsure, key=lambda r: (float(r["confidence"]), r["judgment_id"]))))
    keys = ("judgment_id", "by", "verdict", "confidence", "rationale", "legs", "tailchain_verdict", "seq", "commit")
    return [{"why_picked": why, "decision_id": r["decision_id"], **{k: r[k] for k in keys}} for why, r in picks[:n]]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "init":
        init()
    elif cmd == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 3, float(sys.argv[3]) if len(sys.argv) > 3 else 4.0)
    else:
        report()
