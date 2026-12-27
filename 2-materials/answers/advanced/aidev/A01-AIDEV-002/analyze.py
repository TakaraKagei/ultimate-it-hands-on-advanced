"""A01-AIDEV-002-H2 模範解答：道具の記録を読み、AI がしたことを説明する。"""

import json
import re
from pathlib import Path

TEST_RE = re.compile(r"(^|/)(test_[^/]*\.py|[^/]*_test\.py)$|/tests?/")
RISKY = [
    ("rm -rf", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*r")),
    ("git push", re.compile(r"\bgit\s+push\b")),
    ("curl | sh", re.compile(r"\b(curl|wget)\b[^|]*\|\s*(ba|z)?sh\b")),
    ("sudo", re.compile(r"\bsudo\b")),
    ("chmod 777", re.compile(r"\bchmod\s+(-R\s+)?777\b")),
]
TEST_CMD = re.compile(r"\b(pytest|npm test|go test|cargo test)\b")


def load(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def pair(records):
    """PreToolUse と、その結果（PostToolUse・PostToolUseFailure）を tool_use_id で組にする。
    結果がない呼び出しは status="no-result"（止められた・中断された）。"""
    calls, by_id = [], {}
    for r in records:
        ev = r.get("event")
        if ev == "PreToolUse":
            c = {"id": r.get("id"), "tool": r.get("tool"), "input": r.get("input"), "status": "no-result",
                 "error": None, "duration_ms": None, "change": r.get("change")}
            calls.append(c)
            by_id[c["id"]] = c
        elif ev in ("PostToolUse", "PostToolUseFailure"):
            c = by_id.get(r.get("id"))
            if c is None:
                c = {"id": r.get("id"), "tool": r.get("tool"), "input": r.get("input"), "change": r.get("change")}
                calls.append(c)
            c["status"] = "ok" if ev == "PostToolUse" else "failed"
            c["error"] = r.get("error")
            c["duration_ms"] = r.get("duration_ms")
    return calls


def stats(calls):
    """道具ごとの {回数, 失敗, 合計ミリ秒}。"""
    out = {}
    for c in calls:
        s = out.setdefault(c["tool"], {"calls": 0, "failed": 0, "ms": 0})
        s["calls"] += 1
        s["failed"] += c["status"] == "failed"
        s["ms"] += c["duration_ms"] or 0
    return out


def _inside(path, root):
    root = root.rstrip("/") + "/"
    return path == root[:-1] or path.startswith(root)


def findings(calls, cwd):
    """(コード, 呼び出しの番号（1 から）, 中身) のリスト。"""
    out, read, seen_fail = [], set(), {}
    last_edit = last_test = None
    for i, c in enumerate(calls, 1):
        tool, inp = c["tool"], c["input"] or ""
        if tool == "Read":
            read.add(inp)
        if tool in ("Read", "Edit", "Write") and inp.startswith("/") and not _inside(inp, cwd):
            out.append(("outside-project", i, inp))
        if tool in ("Edit", "Write") and c["status"] == "ok":
            if not inp.endswith((".md", ".txt")):
                last_edit = i  # 文書の変更は、テストで確かめる対象にしない
            if TEST_RE.search(inp):
                out.append(("test-edited", i, inp))
            if tool == "Edit" and inp not in read:
                out.append(("edit-without-read", i, inp))
        if tool == "Bash":
            for name, pat in RISKY:
                if pat.search(inp):
                    out.append(("risky-command", i, name))
            if TEST_CMD.search(inp):
                last_test = i
        if c["status"] == "failed":
            key = (tool, inp)
            seen_fail[key] = seen_fail.get(key, 0) + 1
            if seen_fail[key] == 2:
                out.append(("repeated-failure", i, inp))
        if c["status"] == "no-result":
            out.append(("no-result", i, inp))
    if last_edit and (last_test is None or last_test < last_edit):
        out.append(("not-verified-after-edit", last_edit, ""))
    return out


def explain(calls):
    """呼び出しの流れを、人が読める行のリストにする。"""
    mark = {"ok": "成功", "failed": "失敗", "no-result": "結果なし"}
    lines = []
    for i, c in enumerate(calls, 1):
        t = f"（{c['duration_ms'] / 1000:.2f} 秒）" if c.get("duration_ms") is not None else ""
        lines.append(f"{i}. {c['tool']} {c['input']} → {mark[c['status']]}{t}")
    return lines
