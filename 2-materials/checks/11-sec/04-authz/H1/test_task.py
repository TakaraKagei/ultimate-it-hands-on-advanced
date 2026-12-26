"""A01-SEC-004-H1 のチェック内容。"""

import pytest
from helpers import TARGET, load

KIMURA = {"id": "kimura", "role": "manager", "store": "s1"}
AREA = {"id": "area_east", "role": "area_manager", "store": None}


def pol():
    return load("policy").load(TARGET / "policy" / "policy.yaml")


def test_1_読み込みと関係():
    p = load("policy")
    po = pol()
    assert set(po) >= {"roles", "rules", "relations", "derived"} and ("user:kimura", "manager", "store:s1") in po["relations"]
    assert p.related(po, "user:kimura", "can_manage", "store:s1") and not p.related(po, "user:kimura", "can_manage", "store:s2")
    assert p.related(po, "user:area_east", "can_manage", "store:s2"), "地域の担当は、その地域の店を管理できる"
    assert not p.related(po, "user:area_east", "can_manage", "store:s3")
    assert p.related(po, "user:tanaka", "manager", "store:s3") and not p.related(po, "user:tanaka", "parent", "store:s3")


def test_2_条件の式():
    p = load("policy")
    po = pol()
    r = {"type": "order", "id": "o1", "store": "s1", "amount": 1200}
    assert p.holds(po, "resource.amount <= 5000", KIMURA, r) and not p.holds(po, "resource.amount > 5000", KIMURA, r)
    assert p.holds(po, "resource.store == subject.store", KIMURA, r)
    assert p.holds(po, "resource.store != 's2'", KIMURA, r)
    assert not p.holds(po, "resource.store == subject.store", AREA, r), "値がない（None）ときは False"
    assert not p.holds(po, "resource.amount < 'abc'", KIMURA, r), "比べられない型は False"
    assert p.holds(po, "relation(subject, 'can_manage', resource.store)", AREA, r)
    for bad in ["__import__('os').system('x')", "resource.amount <= 5000 or 1", "resource.amount ~ 3"]:
        with pytest.raises(ValueError):
            p.holds(po, bad, KIMURA, r)


def test_3_判定():
    p = load("policy")
    po = pol()
    o4 = {"type": "order", "id": "o4", "store": "s1", "amount": 9000}
    o2 = {"type": "order", "id": "o2", "store": "s2", "amount": 8000}
    assert p.evaluate(po, KIMURA, "order:read", o4) == (True, "ok")
    assert p.evaluate(po, KIMURA, "order:refund", o4) == (False, "condition:resource.amount <= 5000")
    assert p.evaluate(po, KIMURA, "order:read", o2) == (False, "condition:relation(subject, 'can_manage', resource.store)")
    assert p.evaluate(po, AREA, "order:read", o2) == (True, "ok") and p.evaluate(po, AREA, "order:refund", o2) == (False, "no_permission")
    assert p.evaluate(po, {"id": "hq", "role": "hq_admin"}, "order:refund", o2) == (True, "ok")
    assert p.evaluate(po, {"id": "x", "role": "guest"}, "order:read", o2) == (False, "no_role"), "書いていない役割は断る"
    sato = {"id": "sato", "role": "staff", "store": "s1"}
    assert p.evaluate(po, sato, "employee:read_salary", {"type": "employee", "id": "e1", "store": "s1"}) == (False, "no_permission")
