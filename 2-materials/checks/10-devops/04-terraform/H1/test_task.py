"""A01-DEVOPS-004-H1 のチェック内容。fixtures/plans.json は、本物の terraform の計画（show -json）を短くしたもの。"""

import json

from helpers import TARGET, load

D = json.loads((TARGET / "fixtures" / "plans.json").read_text())
RULES = json.loads((TARGET / "fixtures" / "rules.json").read_text())["rules"]
ENVS = ["dev", "stg", "prod"]


def test_1_平らにする():
    d = load("drift")
    assert d.flatten({"a": 1, "b": {"c": 2, "d": {"e": 3}}}) == {"a": 1, "b.c": 2, "b.d.e": 3}
    assert d.short("module.service.terraform_data.web[1]") == "web[1]"
    v = d.env_values(D["plans"]["moved/prod"], "prod")
    assert v["db.name"] == "komorebi-{env}-db" and v["db.backup_days"] == 1 and v["web[2].size"] == "large"


def test_2_比べる():
    d = load("drift")
    envs = {e: d.env_values(D["plans"][f"moved/{e}"], e) for e in ENVS}
    c = d.compare(envs)
    assert sorted(c["differ"]) == ["db.size", "network.cidr", "web[0].size"]
    assert c["same"]["db.backup_days"] == 1 and c["same"]["logs.retention_days"] == 7, "コピーのまま、全部 1 日・7 日"
    assert c["missing"]["alarm[0].threshold"] == ["dev", "stg"]
    assert c["missing"]["web[2].size"] == ["dev", "stg"]


def test_3_決まり():
    d = load("drift")
    envs = {e: d.env_values(D["plans"][f"moved/{e}"], e) for e in ENVS}
    assert d.violations(envs, RULES) == [("dev", "*.tags.owner", "missing"), ("prod", "db.backup_days", "< 7"),
                                         ("prod", "logs.retention_days", "< 30"), ("stg", "*.tags.owner", "missing")]
    fixed = {e: d.env_values(D["plans"][f"fixed/{e}"], e, "after") for e in ENVS}
    assert d.violations(fixed, RULES) == []
