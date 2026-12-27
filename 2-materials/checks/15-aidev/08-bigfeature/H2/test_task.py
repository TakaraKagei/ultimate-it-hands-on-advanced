"""A01-AIDEV-008-H2 のチェック内容。"""

import sys

from helpers import TARGET, load


def _pop():
    sys.path.insert(0, str(TARGET / "tools"))
    import population
    return population


def test_1_いつも同じ数():
    f = load("flags")
    a = f.bucket("pickup-time", "u00001")
    assert a == f.bucket("pickup-time", "u00001") and 0 <= a < 100
    assert f.bucket("pickup-time", "u00001") != f.bucket("other-flag", "u00001")


def test_2_決める順番():
    f = load("flags")
    u = {"id": "u1", "staff": True}
    assert f.enabled({"name": "x", "percent": 100, "kill": True, "allow": ["u1"]}, u) is False
    assert f.enabled({"name": "x", "percent": 100, "deny": ["u1"]}, u) is False
    assert f.enabled({"name": "x", "percent": 0, "allow": ["u1"]}, u) is True
    assert f.enabled({"name": "x", "percent": 0, "staff": True}, u) is True
    assert f.enabled({"name": "x", "percent": 0}, u) is False


def test_3_割合と単調():
    f = load("flags")
    users = _pop().users()
    for p in (5, 25, 50):
        n = sum(f.enabled({"name": "pickup-time", "percent": p}, u) for u in users)
        assert abs(n / len(users) * 100 - p) < 1.5, f"{p}% のはずが {n / len(users):.1%}"
    assert f.monotonic(users, "pickup-time", 5, 25) and f.monotonic(users, "pickup-time", 25, 50)


def test_4_段階的な公開で早く止まる():
    f = load("flags")
    pop = _pop()
    users = pop.users()
    big = f.rollout(users, "pickup-time", [{"percent": 100}], pop.bug_old_app)
    assert big["stopped_at"] == 0 and big["affected"] == 1555
    st = [{"staff": True, "percent": 0}, {"percent": 1}, {"percent": 5}, {"percent": 25}, {"percent": 100}]
    r = f.rollout(users, "pickup-time", st, pop.bug_old_app, threshold=0.02, min_users=50)
    assert r["stopped_at"] == 1, "社員の 30 人は少なすぎて判断しない。1% の段階で止まるはずです"
    assert r["stages"][0]["enabled"] == 30 and r["affected"] == 29
    assert {"percent", "staff", "enabled", "errors", "rate"} <= set(r["stages"][1])


def test_5_問題がなければ最後まで():
    f = load("flags")
    users = _pop().users()
    r = f.rollout(users, "pickup-time", [{"percent": 5}, {"percent": 100}], lambda u: False)
    assert r["stopped_at"] is None and r["affected"] == 0 and r["stages"][-1]["enabled"] == 20000
