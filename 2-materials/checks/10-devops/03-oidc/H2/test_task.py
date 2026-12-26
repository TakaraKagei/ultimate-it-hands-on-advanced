"""A01-DEVOPS-003-H2 のチェック内容。fixtures/roles.json は練習用の信頼ポリシー。"""

import json

from helpers import TARGET, load

ROLES = json.loads((TARGET / "fixtures" / "roles.json").read_text())


def claims(sub, aud="sts.amazonaws.com"):
    return {"iss": "https://token.actions.githubusercontent.com", "aud": aud, "sub": sub}


def test_1_条件():
    t = load("trust")
    assert t.like("repo:komorebi/shop:ref:refs/heads/*", "repo:komorebi/shop:ref:refs/heads/feature/x")
    assert not t.like("repo:komorebi/shop:*", "repo:komorebi/shop2:x")
    assert t.like("a?c", "abc") and not t.like("a?c", "ac")
    k = "token.actions.githubusercontent.com:sub"
    assert t.cond_ok("StringEquals", k, ["x", "y"], {"sub": "y"})
    assert not t.cond_ok("StringEquals", "token.actions.githubusercontent.com:environment", "prod", {"sub": "y"})


def test_2_ロールを使えるか():
    t = load("trust")
    main = claims("repo:komorebi/shop:ref:refs/heads/main")
    prod = claims("repo:komorebi/shop:environment:prod")
    other = claims("repo:attacker/shop:ref:refs/heads/main")
    assert t.can_assume(ROLES["yamada_deploy"], other), "repo:* は、ほかの人のリポジトリにも合う"
    assert [t.can_assume(ROLES["deploy_prod"], c) for c in (main, prod, other)] == [False, True, False]
    assert [t.can_assume(ROLES["read_only"], c) for c in (main, prod, other)] == [True, True, False]
    assert not t.can_assume(ROLES["deploy_prod"], claims("repo:komorebi/shop:environment:prod", aud="other"))
    deny = {"Statement": [dict(ROLES["deploy_prod"]["Statement"][0], Effect="Deny")]}
    assert not t.can_assume(deny, prod)


def test_3_危ないところと漏れたとき():
    t = load("trust")
    assert t.warnings(ROLES["yamada_deploy"]) == ["no_aud", "sub_any_repo"]
    assert t.warnings(ROLES["deploy_prod"]) == [] and t.warnings(ROLES["read_only"]) == []
    assert t.warnings({"Statement": [{"Condition": {}}]}) == ["no_aud", "no_sub"]
    assert t.exposure_hours(2400, rotate_every=8760) == 6360
    assert t.exposure_hours(0.25, expires_at=1) == 0.75
    assert t.exposure_hours(5, revoked_at=7, rotate_every=2160) == 2
    assert t.exposure_hours(5) is None
