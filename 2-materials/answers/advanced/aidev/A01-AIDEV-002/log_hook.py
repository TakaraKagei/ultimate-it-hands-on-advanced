"""A01-AIDEV-002-H1 模範解答：Claude Code の Hooks から呼ばれ、道具の呼び出しを 1 行ずつ記録する。

Claude Code は、標準入力に JSON を 1 つ渡して、このスクリプトを動かす。
記録は失敗しても Claude Code の作業を止めないように、いつも終了コード 0 で終わる。
"""

import json
import os
import re
import sys
import time
from pathlib import Path

LIMIT = 300
PATTERNS = [
    (re.compile(r"(?i)\b([A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|PASSWD|API_?KEY)[A-Z0-9_]*)\s*([=:])\s*(\S+)"), r"\1\2***"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"), "sk-***"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AKIA***"),
    (re.compile(r"(?i)\b(Bearer)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 ***"),
]


def redact(text):
    """鍵やパスワードらしいところを *** にする。"""
    for pat, rep in PATTERNS:
        text = pat.sub(rep, text)
    return text


def clip(text, limit=LIMIT):
    text = str(text)
    return text if len(text) <= limit else text[:limit] + f"…(+{len(text) - limit})"


def summarize(event):
    """Hooks の入力 1 つを、記録の 1 行（辞書）にする。中身は縮めて、秘密は隠す。"""
    ev = event.get("hook_event_name", "?")
    rec = {"event": ev, "session": event.get("session_id"), "cwd": event.get("cwd")}
    if "tool_name" in event:
        rec["tool"] = event["tool_name"]
        rec["id"] = event.get("tool_use_id")
        inp = event.get("tool_input") or {}
        if "command" in inp:
            rec["input"] = clip(redact(inp["command"]))
        elif "file_path" in inp:
            rec["input"] = inp["file_path"]
            if "old_string" in inp:
                rec["change"] = [len(inp.get("old_string", "")), len(inp.get("new_string", ""))]
        else:
            rec["input"] = clip(redact(json.dumps(inp, ensure_ascii=False)), 200)
    if ev == "PostToolUse":
        rec["ok"] = True
        rec["resp_chars"] = len(json.dumps(event.get("tool_response"), ensure_ascii=False))
    elif ev == "PostToolUseFailure":
        rec["ok"] = False
        rec["error"] = clip(redact(str(event.get("error", ""))))
    if "duration_ms" in event:
        rec["duration_ms"] = event["duration_ms"]
    if ev == "UserPromptSubmit":
        rec["prompt"] = clip(redact(event.get("prompt", "")), 200)
    return rec


def log_path():
    if os.environ.get("UITHO_HOOK_LOG"):
        return Path(os.environ["UITHO_HOOK_LOG"])
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    return Path(root) / ".claude" / "logs" / "tools.jsonl"


def main(stdin=sys.stdin):
    try:
        event = json.loads(stdin.read() or "{}")
        rec = {"ts": round(time.time(), 3), **summarize(event)}
        p = log_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception as e:  # 記録の失敗で、AI の作業を止めない
        print(f"log_hook: {type(e).__name__}: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
