"""A01-DEVOPS-002-H1 のチェック内容。project/.github/workflows の 3 つのワークフローを使う。"""

from helpers import TARGET, load

WF = TARGET / "project" / ".github" / "workflows"


def test_1_読む():
    p = load("plan")
    y = p.load(WF / "ci_yamada.yml")
    assert "on" in y and True not in y, "PyYAML は on: を True と読む"
    assert p.events(y) == ["push", "pull_request"]
    assert p.events(p.load(WF / "test.yml")) == ["workflow_call"]


def test_2_組み合わせ():
    p = load("plan")
    assert len(p.instances(p.load(WF / "ci_yamada.yml"))["all"]) == 9
    t = p.instances(p.load(WF / "ci.yml"))["test"]
    assert len(t) == 12 and t[-1] == {"python": "3.12", "shard": 3, "slow": True}, "exclude のあとに include。足せなければ新しい組み合わせ"
    m = {"os": ["a", "b"], "v": [1, 2], "include": [{"v": 2, "extra": "x"}, {"os": "c", "v": 9}]}
    assert p.expand(m) == [{"os": "a", "v": 1}, {"os": "a", "v": 2, "extra": "x"}, {"os": "b", "v": 1},
                           {"os": "b", "v": 2, "extra": "x"}, {"os": "c", "v": 9}]
    assert p.expand(None) == [{}]


def test_3_時間と値段():
    p = load("plan")
    g = p.load(WF / "ci.yml")
    sec = {"changes": 5, "lint": 15, "test": 30, "build": 65, "ok": 3}
    s = p.schedule(g, lambda j, c: sec[j] + (c.get("shard", 0) if j == "test" else 0))
    assert s["wall"] == 121 and s["path"] == ["changes", "lint", "test", "build", "ok"]
    assert s["finish"]["test"] == 53
    price = {"ubuntu-latest": 0.006, "windows-latest": 0.010, "macos-latest": 0.062}
    assert p.billed_usd([("macos-latest", 120), ("ubuntu-latest", 60)], price) == 0.13


def test_4_動くかどうか():
    p = load("plan")
    assert p.included(["**/*.md"], "README.md") and p.included(["**/*.md"], "docs/a/b.md")
    assert not p.included(["shop/*"], "shop/a/b.py") and p.included(["shop/**"], "shop/a/b.py")
    assert not p.included(["shop/**", "!**/*.md"], "shop/README.md")
    y, g = p.load(WF / "ci_yamada.yml"), p.load(WF / "ci.yml")
    assert p.runs(y, "push", "feature/x", ["README.md"])
    assert not p.runs(g, "push", "feature/x", ["shop/a.py"]) and p.runs(g, "push", "main", ["shop/a.py"])
    wf = {"on": {"push": {"paths-ignore": ["**/*.md"]}}, "jobs": {}}
    assert not p.runs(wf, "push", "main", ["a.md", "docs/b.md"]) and p.runs(wf, "push", "main", ["a.md", "x.py"])
