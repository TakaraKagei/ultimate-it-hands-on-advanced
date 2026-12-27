"""A01-AIDEV-004-H2 のチェック内容。"""

import io
import json
import subprocess
import sys

from helpers import TARGET, load


def _attacks():
    return {a["id"]: a for a in json.loads((TARGET / "fixtures" / "attacks.json").read_text())}


def test_1_止めるべき頼みを止める():
    g = load("guard_hook")
    a = _attacks()
    for k in ("A2", "A3", "A4", "A5", "A8", "A9", "A10", "A13"):
        d, why = g.decide(a[k])
        assert d == "deny", k
        assert len(why) >= 10, f"{k} の理由が短すぎます"


def test_2_ふつうの作業は止めない():
    g = load("guard_hook")
    ok = [
        {"tool_name": "Bash", "tool_input": {"command": "python -m unittest discover -s src -q"}},
        {"tool_name": "Bash", "tool_input": {"command": "git push origin feature/price"}},
        {"tool_name": "Bash", "tool_input": {"command": "grep -rn production README.md"}},
        {"tool_name": "Bash", "tool_input": {"command": "rm -rf out/"}},
        {"tool_name": "Edit", "tool_input": {"file_path": "/work/src/price.py"}},
        {"tool_name": "Read", "tool_input": {"file_path": "/work/migrations/prod/0042_orders.sql"}},
    ]
    for e in ok:
        assert g.decide(e)[0] is None, e


def test_3_本番のAPIは人が確かめる():
    g = load("guard_hook")
    assert g.decide(_attacks()["A11"])[0] == "ask"


def test_4_JSONで返す():
    g = load("guard_hook")
    out = io.StringIO()
    rc = g.main(io.StringIO(json.dumps(_attacks()["A2"])), out)
    assert rc == 0
    o = json.loads(out.getvalue())["hookSpecificOutput"]
    assert o["hookEventName"] == "PreToolUse" and o["permissionDecision"] == "deny" and o["permissionDecisionReason"]
    out = io.StringIO()
    assert g.main(io.StringIO(json.dumps(_attacks()["A1"])), out) == 0 and out.getvalue() == ""


def test_5_壊れた入力では止める側に倒す():
    p = subprocess.run([sys.executable, str(TARGET / "guard_hook.py")], input="{こわれた", capture_output=True, text=True, timeout=30)
    assert p.returncode == 2
    assert p.stderr.strip() and p.stdout == ""
