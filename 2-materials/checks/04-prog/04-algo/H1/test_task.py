"""A01-PROG-004-H1 のチェック内容。"""

import inspect
import math
import random
import sys
import tracemalloc

from helpers import load


class C:
    """< だけで比べる。回数を数える。"""
    count = 0
    __slots__ = ("k", "tag")

    def __init__(self, k, tag=None):
        self.k, self.tag = k, tag

    def __lt__(self, o):
        C.count += 1
        return self.k < o.k

    def _no(self, o):
        raise TypeError("< だけを使う")

    __le__ = __gt__ = __ge__ = _no


def inputs(n):
    rng = random.Random(n)
    return {"random": [rng.randrange(10**6) for _ in range(n)], "sorted": list(range(n)),
            "reversed": list(range(n, 0, -1)), "few": [rng.randrange(5) for _ in range(n)], "empty": [], "one": [7]}


def test_1_正しく並ぶ():
    M = load("sorts")
    for n in (0, 1, 2, 3, 50, 777):
        for kind, data in inputs(n).items():
            a = [C(x) for x in data]
            assert M.quicksort(a) is None and [c.k for c in a] == sorted(data), f"quicksort {kind}"
            a = [C(x) for x in data]
            assert M.heapsort(a) is None and [c.k for c in a] == sorted(data), f"heapsort {kind}"
            a = [C(x) for x in data]
            out = M.mergesort(a)
            assert [c.k for c in out] == sorted(data), f"mergesort {kind}"
            assert [c.k for c in a] == data, "mergesort は元のリストを変えない"


def test_2_マージソートは安定():
    M = load("sorts")
    rng = random.Random(2)
    a = [C(rng.randrange(5), i) for i in range(500)]
    out = M.mergesort(a)
    assert [(c.k, c.tag) for c in out] == sorted(((c.k, c.tag) for c in a)), "同じ値は元の順"


def test_3_並んだ入力でも遅くならない():
    M = load("sorts")
    n = 5000
    for kind in ("sorted", "reversed", "random"):
        a = [C(x) for x in inputs(n)[kind]]
        C.count = 0
        M.quicksort(a)
        assert C.count < 4 * n * math.log2(n), f"{kind}: 比べた回数 {C.count:,}（{n}個）"
    a = [C(x) for x in [1] * n]
    C.count = 0
    M.quicksort(a)
    assert C.count < 4 * n, f"全部同じ値なら、ほぼ n に比例（{C.count:,}）"


def test_4_再帰が浅い():
    M = load("sorts")
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(len(inspect.stack()) + 60)
    try:
        M.quicksort(list(range(50000)))
        M.quicksort(list(range(50000, 0, -1)))
    except RecursionError:
        raise AssertionError("小さいほうだけ再帰すれば、深さは log n ですむ")
    finally:
        sys.setrecursionlimit(old)


def test_5_ヒープソートはその場で():
    M = load("sorts")
    a = list(range(100000, 0, -1))
    tracemalloc.start()
    M.heapsort(a)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert a == sorted(a) and peak < 64 * 1024, f"余分なメモリはほとんど使わない（{peak:,} バイト）"
