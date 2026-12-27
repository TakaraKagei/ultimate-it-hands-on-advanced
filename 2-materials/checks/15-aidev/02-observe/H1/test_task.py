"""A01-AIDEV-002-H1 のチェック内容。"""

import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from helpers import TARGET, load

EVENTS = [json.loads(x) for x in (TARGET / "fixtures" / "session.jsonl").read_text(encoding="utf-8").splitlines()]


def test_1_秘密を隠す():
    h = load("log_hook")
    assert h.redact("export SHOP_API_TOKEN=abc123 && run") == "export SHOP_API_TOKEN=*** && run"
    assert h.redact("password: hunter2") == "password:***" or h.redact("password: hunter2") == "password: ***"
    assert "sk-***" in h.redact("key sk-test-abcdefgh12345678")
    assert h.redact("Authorization: Bearer abcdefghijkl") == "Authorization: Bearer ***"
    assert h.redact("python -m pytest -q") == "python -m pytest -q"


def test_2_記録の1行():
    h = load("log_hook")
    pre = h.summarize(EVENTS[1])
    assert pre["event"] == "PreToolUse" and pre["tool"] == "Bash" and pre["id"] == "toolu_demo_001"
    assert pre["input"] == "python -m pytest -q" and "ok" not in pre
    fail = h.summarize(EVENTS[2])
    assert fail["ok"] is False and "3 failed" in fail["error"] and fail["duration_ms"] == 1210
    ok = h.summarize(EVENTS[4])
    assert ok["ok"] is True and ok["input"] == "/home/dev/shop/price.py" and ok["resp_chars"] > 0
    edit = h.summarize(EVENTS[10])
    assert edit["tool"] == "Edit" and edit["change"] == [23, 52]
    assert h.summarize(EVENTS[0])["prompt"].startswith("テストが")
    tok = [h.summarize(e) for e in EVENTS if "deploy_check" in json.dumps(e)]
    assert all("sk-test" not in json.dumps(r) for r in tok)
    long = {**EVENTS[1], "tool_input": {"command": "echo " + "x" * 1000}}
    assert len(h.summarize(long)["input"]) < 400


def test_3_いつも終了コード0で記録する():
    d = Path(tempfile.mkdtemp())
    log = d / "t.jsonl"
    env = {**os.environ, "UITHO_HOOK_LOG": str(log)}
    script = str(TARGET / "log_hook.py")
    for line in [json.dumps(EVENTS[1]), "{こわれた"]:
        r = subprocess.run([sys.executable, script], input=line, text=True, capture_output=True, env=env, timeout=30)
        assert r.returncode == 0, "記録の失敗で、Claude Code の作業を止めない（終了コード 2 にしない）"
    rows = [json.loads(x) for x in log.read_text().splitlines()]
    assert len(rows) == 1 and "ts" in rows[0] and rows[0]["tool"] == "Bash"


def test_4_置き場所():
    h = load("log_hook")
    old = dict(os.environ)
    try:
        os.environ.pop("UITHO_HOOK_LOG", None)
        os.environ["CLAUDE_PROJECT_DIR"] = "/home/dev/shop"
        assert h.log_path() == Path("/home/dev/shop/.claude/logs/tools.jsonl")
    finally:
        os.environ.clear()
        os.environ.update(old)
