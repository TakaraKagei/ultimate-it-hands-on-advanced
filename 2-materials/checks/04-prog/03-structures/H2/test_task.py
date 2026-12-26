"""A01-PROG-003-H2 のチェック内容。"""

import heapq
import random

from helpers import load


def ok_heap(a):
    return all(a[k] <= a[c] for k in range(len(a)) for c in (2 * k + 1, 2 * k + 2) if c < len(a))


def test_1_ヒープ():
    M = load("heap_tree")
    rng = random.Random(1)
    h, ref = M.MinHeap(), []
    for _ in range(3000):
        if rng.random() < 0.6 or not ref:
            x = rng.randrange(500)
            h.push(x)
            heapq.heappush(ref, x)
        else:
            assert h.pop() == heapq.heappop(ref)
        assert len(h) == len(ref) and ok_heap(h.items)
        if ref:
            assert h.peek() == ref[0]
    for fn in (M.MinHeap().pop, M.MinHeap().peek):
        try:
            fn()
        except IndexError:
            pass
        else:
            raise AssertionError("空なら IndexError")


def test_2_まとめて作る():
    M = load("heap_tree")
    data = [random.Random(2).randrange(1000) for _ in range(1)] + list(range(500, 0, -1))
    h = M.MinHeap(data)
    assert ok_heap(h.items) and sorted(h.items) == sorted(data)
    assert [h.pop() for _ in range(len(data))] == sorted(data)


def test_3_上位k件():
    M = load("heap_tree")
    rng = random.Random(3)
    rows = [(f"I{i}", rng.randrange(50)) for i in range(2000)]
    for k in (0, 1, 10, 2500):
        got = M.top_k(rows, k, key=lambda r: r[1])
        assert got == sorted(rows, key=lambda r: r[1], reverse=True)[:k], "同じ値なら、先に来たものが先"
    assert M.top_k(iter([3, 1, 2]), 2) == [3, 2], "イテレータでもよい"


def test_4_木():
    M = load("heap_tree")
    t = M.Treap()
    for k in range(5000):
        t.insert(k)
    t.insert(10)
    assert len(t) == 5000
    assert t.height() < 60, f"並んだ順に入れても、深くならない（{t.height()}）"
    assert 4999 in t and 5000 not in t and -1 not in t
    assert t.range(100, 105) == [100, 101, 102, 103, 104] and t.range(5, 5) == []
    rng = random.Random(5)
    keys = rng.sample(range(100000), 3000)
    t2 = M.Treap(seed=9)
    for k in keys:
        t2.insert(k)
    lo, hi = 20000, 40000
    assert t2.range(lo, hi) == sorted(k for k in keys if lo <= k < hi)
