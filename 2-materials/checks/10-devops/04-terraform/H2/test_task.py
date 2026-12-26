"""A01-DEVOPS-004-H2 のチェック内容。"""

import json

from helpers import TARGET, load

D = json.loads((TARGET / "fixtures" / "plans.json").read_text())


def s(r, k):
    return {a: n for a, n in r.summary(D["plans"][k]).items() if n}


def test_1_種類():
    r = load("review")
    assert r.kind({"actions": ["create", "delete"]}) == "replace" == r.kind({"actions": ["delete", "create"]})
    assert r.kind({"actions": ["no-op"], "previous_address": "x"}) == "move" and r.kind({"actions": ["no-op"]}) == "no-op"
    assert s(r, "nomoved/prod") == {"create": 7, "delete": 7}, "moved がないと、全部消して作り直す"
    assert s(r, "moved/prod") == {"move": 7}
    assert s(r, "fixed/stg") == {"update": 4, "replace": 1}
    assert set(r.summary(D["plans"]["moved/dev"])) == set(r.KINDS)


def test_2_変わった所と危ない所():
    r = load("review")
    ups = [r.changed_fields(rc) for rc in D["plans"]["fixed/prod"]["resource_changes"] if rc["actions"] == ["update"]]
    assert sorted(ups) == [["backup_days"], ["retention_days"]]
    assert r.risky(D["plans"]["fixed/stg"], "stg") == [("module.service.terraform_data.db", "destroy_protected")]
    assert len(r.risky(D["plans"]["nomoved/prod"], "prod")) == 7
    assert r.risky(D["plans"]["nomoved/dev"], "dev") == [("terraform_data.db", "destroy_protected")]


def test_3_進めてよいか():
    r = load("review")
    g = {k: r.gate(p, k.split("/")[1]) for k, p in D["plans"].items()}
    assert g == {"nomoved/dev": "block", "moved/dev": "auto", "fixed/dev": "review", "nomoved/stg": "block", "moved/stg": "auto",
                 "fixed/stg": "block", "nomoved/prod": "block", "moved/prod": "auto", "fixed/prod": "review"}
    assert [r.exit_meaning(c) for c in (0, 1, 2)] == ["no_changes", "error", "changes"]
    assert D["exitcodes"]["moved/prod"] == 2 and D["exitcodes"]["after_apply/prod"] == 0, "引っ越しも「変更あり」の 2"
