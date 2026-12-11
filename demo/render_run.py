"""Render a `claude -p --output-format stream-json` run into a readable Markdown transcript.

Keeps the question, every tool call with its arguments, each tool result, and the final answer; drops the session
metadata (local paths, installed plugins) that the raw stream carries."""
import json
import sys


def render(path, question, model, server="tailchain mcp --store bundles/demo.rl", max_chars=2500):
    calls, out = {}, []
    out.append(f"**Question:** {question}\n")
    for line in open(path):
        e = json.loads(line)
        if e.get("type") == "assistant":
            for c in e["message"]["content"]:
                if c["type"] == "tool_use" and c["name"].startswith("mcp__tailchain__"):
                    name = c["name"].removeprefix("mcp__tailchain__")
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
                    if len(body) > max_chars:
                        body = body[:max_chars] + "\n… (truncated here; the full result is the tool's JSON)"
                    out.append(f"<details><summary>Result of <code>{calls[c['tool_use_id']]}</code></summary>\n\n"
                               f"```json\n{body}\n```\n</details>\n")
        elif e.get("type") == "result":
            out.append(f"_Real run of Claude Code (`claude -p`, model {model}) against `{server}`, unedited: "
                       f"{e.get('num_turns')} turns, "
                       f"${e.get('total_cost_usd', 0):.2f}._\n")
    return "\n".join(out)


if __name__ == "__main__":
    print(render(*sys.argv[1:]))
