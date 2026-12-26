"""A01-DEVOPS-006-H2 のチェック内容。fixtures/history.json は、練習用の過去 150 件の PR。"""

import json

import yaml

from helpers import TARGET, load

RULES = yaml.safe_load((TARGET / "policies" / "rules.yaml").read_text())
YR = yaml.safe_load((TARGET / "review" / "yamada_rules.yaml").read_text())
CASES = yaml.safe_load((TARGET / "policies" / "cases.yaml").read_text())
HIST = json.loads((TARGET / "fixtures" / "history.json").read_text())


def test_1_テスト():
    r = load("rollout")
    assert r.run_tests(RULES, CASES) == []
    assert r.coverage(RULES, CASES) == ["wf-prod-environment"]
    bad = dict((n, (m, x)) for n, m, x in r.run_tests(YR, CASES))
    assert bad["prtでラベルだけ"] == ([], ["y-no-prt"]) and bad["良いCI"] == ([], ["y-pin-all"])


def test_2_影の運用():
    r = load("rollout")
    s = r.shadow(RULES, HIST)
    assert s["wf-permissions-set"] == {"hits": 33, "tp": 24, "fp": 9, "missed": 0, "precision": 0.727, "recall": 1.0}
    assert s["wf-prt-no-head-checkout"]["missed"] == 3 and s["wf-pin-sha"]["missed"] == 6
    assert s["tf-db-no-replace"]["precision"] is None
    y = r.shadow(YR, HIST)
    assert (y["y-no-prt"]["hits"], y["y-no-prt"]["fp"]) == (25, 14)


def test_3_強さと止まる数():
    r = load("rollout")
    p = r.promote(r.shadow(RULES, HIST))
    assert p["wf-permissions-set"] == "advisory" and p["wf-prod-environment"] == "soft"
    assert p["wf-no-write-all"] == "hard" and p["tf-prod-no-destroy"] == "keep-shadow"
    assert r.blocked_prs(RULES, HIST) == (21, 0)
    assert r.blocked_prs(YR, HIST) == (124, 29)
