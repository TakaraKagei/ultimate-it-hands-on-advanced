"""A01-PROG-004-H2 のチェック内容。"""

import math
import random

from helpers import load

NS = [1000, 2000, 4000, 8000, 16000]


def noisy(f, seed):
    rng = random.Random(seed)
    return [f(n) * rng.uniform(0.95, 1.05) for n in NS]


def test_1_倍にしたときの比():
    G = load("growth")
    assert G.doubling([10, 20, 40], [3, 12, 48]) == [4.0, 4.0]
    for bad in (([10], [1]), ([10, 20], [1]), ([1, 2], [1, 2]), ([10, 20], [0, 1])):
        try:
            G.doubling(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} は ValueError")


def test_2_傾き():
    G = load("growth")
    assert abs(G.slope(NS, [n * n for n in NS]) - 2) < 1e-9
    assert abs(G.slope(NS, [5 * n for n in NS]) - 1) < 1e-9
    assert abs(G.slope(NS, [7.0] * 5)) < 1e-9
    s = G.slope(NS, [n * math.log2(n) for n in NS])
    assert 1.05 < s < 1.2, s
    try:
        G.slope([100, 100], [1, 2])
    except ValueError:
        pass
    else:
        raise AssertionError("n がみな同じなら ValueError")


def test_3_増え方を当てる():
    G = load("growth")
    assert set(G.MODELS) == {"1", "log n", "n", "n log n", "n^2"}
    cases = {"1": lambda n: 3, "log n": lambda n: math.log2(n), "n": lambda n: 2 * n,
             "n log n": lambda n: n * math.log2(n), "n^2": lambda n: n * n / 2}
    for seed in range(5):
        for name, f in cases.items():
            assert G.guess(NS, noisy(f, seed)) == name, f"{name}（seed {seed}）"


def test_4_本物の回数():
    G = load("growth")
    selection = [n * (n - 1) // 2 for n in NS]
    assert G.guess(NS, selection) == "n^2"
    timsort_sorted = [n - 1 for n in NS]
    assert G.guess(NS, timsort_sorted) == "n"
