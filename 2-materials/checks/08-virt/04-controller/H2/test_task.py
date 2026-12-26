"""A01-VIRT-004-H2 のチェック内容。"""

from helpers import load

RS = {"name": "web", "replicas": 3, "selector": "app=web"}


def P(name, owner="web", phase="Running", node="n1", created=0, labels=None, deleting=False):
    return {"name": name, "labels": labels or {"app": "web"}, "owner": owner, "phase": phase, "node": node,
            "created": created, "deleting": deleting}


def test_1_足りない_多い():
    c = load("controller")
    assert c.reconcile(RS, []) == {"adopt": [], "create": 3, "delete": []}
    assert c.reconcile(RS, [P("a"), P("b"), P("c")]) == {"adopt": [], "create": 0, "delete": []}
    r = c.reconcile(RS, [P("a"), P("b", deleting=True), P("x", owner="other")])
    assert r["create"] == 2, "消している途中とほかの持ち主の Pod は数えない"


def test_2_引き取る():
    c = load("controller")
    pods = [P("a"), P("orphan", owner=None), P("stranger", owner=None, labels={"app": "db"})]
    r = c.reconcile(RS, pods)
    assert r == {"adopt": ["orphan"], "create": 1, "delete": []}, "持ち主のいない、セレクタに合う Pod だけ引き取る"


def test_3_消す順番():
    c = load("controller")
    pods = [P("old-n1", node="n1", created=1), P("new-n1", node="n1", created=9), P("mid-n2", node="n2", created=5),
            P("pending", phase="Pending", node=None, created=2), P("n1-c", node="n1", created=3)]
    assert c.reconcile({**RS, "replicas": 2}, pods)["delete"] == ["pending", "new-n1", "n1-c"]
    assert c.reconcile({**RS, "replicas": 4}, pods)["delete"] == ["pending"]
    assert c.reconcile({**RS, "replicas": 0}, pods)["delete"][-1] == "mid-n2"


def test_4_ローリングアップデート():
    c = load("controller")
    assert c.resolve("25%", 10, True) == 3 and c.resolve("25%", 10, False) == 2 and c.resolve(2, 10, True) == 2
    assert c.rollout_plan(4) == [(4, 0), (4, 1), (2, 1), (2, 3), (0, 3), (0, 4)]
    assert c.rollout_plan(3, 1, 0) == [(3, 0), (3, 1), (2, 1), (2, 2), (1, 2), (1, 3), (0, 3)]
    assert c.rollout_plan(3, 0, 1) == [(3, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2), (0, 3)]
    assert c.rollout_plan(10, "30%", "10%") == [(10, 0), (10, 3), (6, 3), (6, 7), (2, 7), (2, 10), (0, 10)]
    for d, s, u in [(4, "25%", "25%"), (7, 2, 1), (5, 0, 2)]:
        for o, n in c.rollout_plan(d, s, u):
            assert o + n <= d + c.resolve(s, d, True) and o + n >= d - c.resolve(u, d, False)
    try:
        c.rollout_plan(3, 0, "10%")
    except ValueError:
        pass
    else:
        raise AssertionError("3台の 10% は切り捨てで 0。両方 0 は ValueError")


def test_5_やり直しの待ち時間():
    c = load("controller")
    assert [c.backoff(i) for i in range(8)] == [0, 10, 20, 40, 80, 160, 300, 300]
    assert c.crash_timeline(7) == [0, 10, 30, 70, 150, 310, 610]
    assert c.crash_timeline(3, run_seconds=2) == [0, 12, 34]
