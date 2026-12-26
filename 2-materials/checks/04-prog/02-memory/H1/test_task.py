"""A01-PROG-002-H1 のチェック内容。"""

import sys

from helpers import load

gs = sys.getsizeof


def test_1_入れ物():
    M = load("memsize")
    assert M.deep_size([]) == gs([])
    d = {"key": 1000}
    k = next(iter(d))
    assert M.deep_size(d) == gs(d) + gs(k) + gs(1000)
    t = (1.5, "x" * 40)
    assert M.deep_size(t) == gs(t) + gs(1.5) + gs(t[1])
    s = frozenset({"a" * 30})
    assert M.deep_size(s) == gs(s) + gs("a" * 30)


def test_2_同じものは1回():
    M = load("memsize")
    x = "共有" * 50
    lst = [x, x, x]
    assert M.deep_size(lst) == gs(lst) + gs(x)
    a = []
    a.append(a)
    assert M.deep_size(a) == gs(a), "自分を含む入れ物でも止まる"
    assert M.deep_size([len, int, sys]) == gs([len, int, sys]), "関数・型・モジュールはたどらない"


def test_3_インスタンス():
    M = load("memsize")

    class P:
        pass

    p = P()
    p.items = [10 ** 30]
    want = gs(p) + gs(p.__dict__) + gs("items") + gs(p.items) + gs(10 ** 30)
    assert M.deep_size(p) == want


def test_4_slotsの行():
    M = load("memsize")
    assert M.Row.__slots__ == ("store", "path", "status", "ms")
    r = M.Row("S01", "/menu", 200, 42)
    assert not hasattr(r, "__dict__"), "__slots__ なら __dict__ がない"
    assert M.deep_size(r) == gs(r) + gs("S01") + gs("/menu") + gs(200) + gs(42)
    assert r == M.Row("S01", "/menu", 200, 42) and r != M.Row("S01", "/menu", 200, 43)
    assert repr(r) == "Row('S01', '/menu', 200, 42)"
    a = M.to_row({"store": "".join(["S", "05"]), "path": "".join(["/", "cart"]), "status": 200, "ms": 1})
    b = M.to_row({"store": "".join(["S", "05"]), "path": "".join(["/", "cart"]), "status": 404, "ms": 2})
    assert a.store is b.store and a.path is b.path, "同じ文字は sys.intern で1つにする"
    d = {"store": "S01", "path": "/menu", "status": 200, "ms": 42}
    assert M.deep_size(M.to_row(d)) < M.deep_size(d)
