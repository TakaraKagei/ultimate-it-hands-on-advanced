"""A01-PROG-007-H1 のチェック内容。"""

import random

from helpers import load


def test_1_作る():
    P = load("proptest")
    rng = random.Random(1)
    g = P.integers(-5, 5)
    vals = {g.draw(rng) for _ in range(500)}
    assert vals == set(range(-5, 6))
    s = P.sampled_from(["a", "b", "c"])
    assert {s.draw(rng) for _ in range(100)} == {"a", "b", "c"}
    lg = P.lists(P.integers(0, 9), max_len=4)
    xs = [lg.draw(rng) for _ in range(300)]
    assert {len(x) for x in xs} == {0, 1, 2, 3, 4} and all(0 <= v <= 9 for x in xs for v in x)
    for bad in (lambda: P.integers(3, 2), lambda: P.sampled_from([])):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("ValueError")


def test_2_小さくする候補():
    P = load("proptest")
    g = P.integers(0, 1000)
    c = list(g.shrink(100))
    assert c[0] == 0 and 99 in c and all(0 <= x < 100 for x in c)
    assert list(g.shrink(0)) == []
    assert list(P.integers(10, 20).shrink(15))[0] == 10, "0 が入らないなら lo に近づける"
    assert list(P.integers(-20, -10).shrink(-15))[0] == -10
    assert list(P.integers(-50, 50).shrink(-8))[0] == 0 and -7 in list(P.integers(-50, 50).shrink(-8))
    assert list(P.sampled_from("abc").shrink("c")) == ["a", "b"]
    lc = list(P.lists(P.integers(0, 9)).shrink([3, 4]))
    assert lc[0] == [] and [4] in lc and [3] in lc and [0, 4] in lc


def test_3_成り立つ():
    P = load("proptest")
    assert P.check(lambda xs: sorted(sorted(xs)) == sorted(xs), P.lists(P.integers(-100, 100))) is None
    calls = []
    P.check(lambda a: calls.append(a) or True, P.integers(0, 10), runs=37)
    assert len(calls) == 37


def test_4_崩れて小さくなる():
    P = load("proptest")
    f = P.check(lambda xs: sum(xs) < 100, P.lists(P.integers(0, 1000)))
    assert f is not None and f.args == ([100],), f
    assert f.tries >= 1 and f.shrinks >= 1 and f.error
    f = P.check(lambda a, b: a + b < 50, P.integers(0, 100), P.integers(0, 100), seed=3)
    assert f.args[0] + f.args[1] == 50 and 0 in f.args, f
    f = P.check(lambda x: 1 / (x - 7) is not None, P.integers(0, 100))
    assert f.args == (7,) and "ZeroDivisionError" in f.error, "例外でも失敗。メッセージに例外の名前"
    a = P.check(lambda xs: len(xs) < 3, P.lists(P.integers(0, 9)), seed=5)
    b = P.check(lambda xs: len(xs) < 3, P.lists(P.integers(0, 9)), seed=5)
    assert a == b and a.args == ([0, 0, 0],), "同じ seed なら同じ結果"
