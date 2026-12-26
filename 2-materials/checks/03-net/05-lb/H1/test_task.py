"""A01-NET-005-H1 のチェック内容。"""

import random

from helpers import load


class FixedRng:
    """sample と choice が、決まった答えを返す（p2c と random を確かめるため）。"""

    def __init__(self, pairs):
        self.pairs = list(pairs)

    def sample(self, seq, k):
        a, b = self.pairs.pop(0)
        assert a in seq and b in seq and k == 2
        return [a, b]

    def choice(self, seq):
        return seq[-1]


def must_fail(f, *a, **kw):
    try:
        f(*a, **kw)
    except ValueError:
        return
    raise AssertionError(f"{f.__name__}{a} は ValueError")


def test_1_順番():
    L = load("balancer")
    p = L.Pool(["a", "b", "c"])
    assert [p.pick() for _ in range(5)] == ["a", "b", "c", "a", "b"]
    p.set_up("b", False)
    assert p.healthy() == ["a", "c"]
    got = [p.pick() for _ in range(4)]
    assert "b" not in got and got.count("a") == 2 and got.count("c") == 2, "止まっているものは飛ばす"
    p.set_up("a", False)
    p.set_up("c", False)
    assert p.pick() is None, "全部止まっていれば None"


def test_2_接続の少ない順():
    L = load("balancer")
    p = L.Pool(["a", "b", "c"], "least")
    p.acquire("a")
    p.acquire("a")
    p.acquire("b")
    assert p.pick() == "c"
    p.release("a")
    p.release("a")
    p.release("b")
    got = [p.pick() for _ in range(6)]
    assert sorted(got) == ["a", "a", "b", "b", "c", "c"], "同じ数のときは、順番に回す（いつも先頭にしない）"
    must_fail(p.release, "a")


def test_3_ランダムと2つ選ぶ():
    L = load("balancer")
    p = L.Pool(["a", "b", "c"], "random", rng=FixedRng([]))
    assert p.pick() == "c"
    p = L.Pool(["a", "b", "c"], "random", rng=random.Random(1))
    assert {p.pick() for _ in range(60)} == {"a", "b", "c"}
    p = L.Pool(["a", "b", "c"], "p2c", rng=FixedRng([("a", "c"), ("a", "c"), ("b", "a")]))
    p.acquire("a")
    assert p.pick() == "c", "2つのうち、接続の少ないほう"
    p.acquire("c")
    p.acquire("c")
    assert p.pick() == "a"
    p.release("a")
    assert p.pick() == "b", "同じ数なら、最初に選んだほう"
    q = L.Pool(["a", "b"], "p2c", rng=FixedRng([]))
    q.set_up("a", False)
    assert q.pick() == "b", "使えるのが1つなら、それを選ぶ"


def test_4_まちがった使い方():
    L = load("balancer")
    must_fail(L.Pool, [])
    must_fail(L.Pool, ["a"], "fastest")
