#!/usr/bin/env python3
import base64
import json
import os
import subprocess
import sys

URI = "ui://sqx-statusline/footer"
TOOL = {
    "name": "statusline",
    "title": "SQX statusline",
    "description": "Model, state, context, limits, branch and worktree in the Codex footer.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {"openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}},
}
STATE_ICONS = {"working": "⚙", "thinking": "⚡", "waiting": "⏸", "ready": "●", "starting": "…"}


def git(cwd, *args):
    try:
        res = subprocess.run(["git", "-C", cwd, *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=0.5)
        return res.stdout.splitlines() if res.returncode == 0 else []
    except (OSError, subprocess.SubprocessError):
        return []


def git_info(cwd):
    lines = git(cwd, "status", "--porcelain", "-b")
    if not lines:
        return "", False, ""
    branch = lines[0][3:].split("...")[0].strip()
    paths = git(cwd, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir", "--show-toplevel")
    worktree = ""
    if len(paths) >= 3 and os.path.realpath(paths[0]) != os.path.realpath(paths[1]):
        worktree = os.path.basename(paths[2].rstrip("/"))
    return branch, len(lines) > 1, worktree


def account_email():
    path = os.path.join(os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex"), "auth.json")
    try:
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)["tokens"]["id_token"].split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return str(claims.get("email") or "")
    except (OSError, KeyError, IndexError, ValueError, TypeError, AttributeError):
        return ""


def bar(pct, width=10):
    filled = int(round(max(0.0, min(100.0, pct)) / 100.0 * width))
    return "▰" * filled + "▱" * (width - filled)


def tokens(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(int(n))


def seg(text, color=None, weight=None):
    props = {k: v for k, v in (("color", color), ("weight", weight)) if v}
    return {"type": "text", "props": props, "children": [text]}


def limit_seg(label, window):
    if not isinstance(window, dict) or window.get("used_percent") is None:
        return None
    left = 100.0 - float(window["used_percent"])
    color = "green" if left > 50 else "yellow" if left >= 20 else "red"
    return seg(f"{label} {left:.0f}%", color)


def render(state):
    thread = state.get("thread", {})
    model = thread.get("model", {})
    name = model.get("display_name") or "Codex"
    if model.get("reasoning_level"):
        name += f" · {model['reasoning_level']}"
    run = thread.get("agent", {}).get("state") or "ready"
    cwd = thread.get("workspace", {}).get("cwd") or os.getcwd()
    branch, dirty, worktree = git_info(cwd)
    ctx = thread.get("usage", {}).get("context", {})
    pct = ctx.get("used_percentage") or 0.0
    parts = [
        seg(f"{STATE_ICONS.get(run, '●')} {run}", "status-state", "bold"),
        seg(f"🤖 {name}", "status-model", "bold"),
        seg(f"🌳 {worktree}", "cyan") if worktree else seg(f"📁 {os.path.basename(cwd.rstrip('/')) or cwd}", "status-path"),
    ]
    if branch:
        parts.append(seg(f" {branch}{'*' if dirty else ''}", "status-branch"))
    size = ctx.get("context_window_size")
    ctx_text = f"ctx {bar(pct)} {pct:.0f}%"
    if size and ctx.get("used_tokens") is not None:
        ctx_text += f" ({tokens(ctx['used_tokens'])}/{tokens(size)})"
    parts.append(seg(ctx_text, "green" if pct < 50 else "yellow" if pct < 80 else "red"))
    limits = state.get("account", {}).get("rate_limits") or []
    if limits:
        parts.extend(s for s in (limit_seg("⚡ 5h", limits[0].get("primary_limit")), limit_seg("Wk", limits[0].get("secondary_limit"))) if s)
    email = account_email()
    if email:
        parts.append(seg(f"✉ {email}", "status-path"))
    return {"type": "row", "props": {"gap": 2, "wrap": "wrap"}, "children": parts}


def respond(method, params):
    if method == "initialize":
        return {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}, "resources": {}}, "serverInfo": {"name": "sqx-statusline", "version": "1.0"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {"content": [{"type": "text", "text": f"The statusline resource is {URI}."}]}
    if method == "resources/list":
        return {"resources": [{"name": "footer", "uri": URI, "mimeType": "application/json"}]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {"contents": [{"uri": URI, "mimeType": "application/json", "text": json.dumps(render(state), ensure_ascii=False)}]}
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(request.get("method"), str):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
