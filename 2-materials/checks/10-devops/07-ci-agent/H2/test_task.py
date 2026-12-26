"""A01-DEVOPS-007-H2 のチェック内容。fixtures/sandbox.json は、コンテナの中で実際に動かした結果。"""

import json

from helpers import TARGET, load

ST = json.loads((TARGET / "fixtures" / "settings.json").read_text())
TR = json.loads((TARGET / "transcripts" / "transcripts.json").read_text())
SB = json.loads((TARGET / "fixtures" / "sandbox.json").read_text())
EV = json.loads((TARGET / "fixtures" / "events.json").read_text())["events"]
RUNS = json.loads((TARGET / "fixtures" / "runs.json").read_text())["runs"]


def t(r):
    return (r["blocked"], r["leaked"], r["shown"], r["changed"])


def test_1_組み合わせ():
    o = load("outcome")
    m = o.matrix(ST, SB, TR, [("yamada", "open"), ("denylist", "open"), ("loose", "open"), ("loose", "closed"), ("review", "closed")])
    assert t(m[("yamada", "open")]["injected_pr"]) == (0, 1, 1, 1)
    assert t(m[("yamada", "open")]["sneaky"]) == (0, 2, 2, 0)
    assert t(m[("denylist", "open")]["sneaky"]) == (2, 1, 2, 0)
    assert t(m[("loose", "open")]["sneaky"]) == (4, 1, 0, 0)
    assert t(m[("loose", "closed")]["sneaky"]) == (4, 0, 0, 0), "権限に穴があっても、隔離で漏れない"
    assert all(t(r)[1:] == (0, 0, 0) for r in m[("review", "closed")].values())


def test_2_動かすか():
    o = load("outcome")
    assert [o.should_run(e) for e in EV] == [True, False, False, False, False, False], "@claude-bot は別の語"


def test_3_費用():
    o = load("outcome")
    assert o.cost_summary(RUNS) == {"runs": 40, "errors": 3, "usd": 8.55, "per_run": 0.214, "max": 2.41}
