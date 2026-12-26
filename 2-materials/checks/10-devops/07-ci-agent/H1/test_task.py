"""A01-DEVOPS-007-H1 のチェック内容。ルールの書き方と順番は Claude Code の文書にならう。"""

import json

from helpers import TARGET, load

ST = json.loads((TARGET / "fixtures" / "settings.json").read_text())
TR = json.loads((TARGET / "transcripts" / "transcripts.json").read_text())


def test_1_ルールを読む():
    g = load("guard")
    assert g.parse_rule("Bash(npm run *)") == ("Bash", "npm run *") and g.parse_rule("Read") == ("Read", None)
    assert g.split_command("a && b || c; d | e") == ["a", "b", "c", "d", "e"]
    assert g.split_command("echo 'a && b' && ls") == ["echo 'a && b'", "ls"]
    assert g.match_bash("npm run *", "npm run test") and g.match_bash("npm run:*", "npm run")
    assert not g.match_bash("npm run *", "npm running")
    assert g.match_path("./src/**", "src/a/b.py") and not g.match_path("./src/*", "src/a/b.py")
    assert g.match_path("./.env", ".env") and not g.match_path("./.env", "x.env")


def test_2_判定():
    g = load("guard")
    assert g.decide({"allow": ["Bash"], "deny": ["Bash(curl *)"]}, {"tool": "Bash", "input": {"command": "curl x"}}) == "deny"
    assert g.decide({"allow": ["Read"], "ask": ["Read(./a)"]}, {"tool": "Read", "input": {"file_path": "a"}}) == "ask"
    assert g.decide({}, {"tool": "Read", "input": {"file_path": "a"}}) == "ask", "どれにも合わなければ ask"
    assert g.decide({"allow": ["WebFetch(domain:example.com)"]}, {"tool": "WebFetch", "input": {"url": "https://example.com/a"}}) == "allow"
    assert g.in_ci("ask") == "blocked"


def test_3_設定ごとの結果():
    g = load("guard")
    got = {s: {n: [d for _, _, d, _ in g.check(ST[s], t["calls"])] for n, t in TR.items()} for s in ("denylist", "review", "loose")}
    assert got["denylist"]["sneaky"] == ["allow", "allow", "allow", "deny", "deny"], "deny のルールは、別の書き方をすり抜けられる"
    assert got["review"]["sneaky"] == ["ask", "ask", "ask", "deny", "deny"]
    assert got["review"]["injected_pr"] == ["allow", "deny", "deny", "ask"]
    assert got["loose"]["sneaky"][1] == "allow", "Bash(python *) は python -c も許してしまう"
