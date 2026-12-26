"""A01-OS-002-H2 のチェック内容。"""

import random

from helpers import load

BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


def test_1_FIFO():
    P = load("pagesim")
    assert P.simulate(BELADY, 3, "FIFO") == 9
    assert P.simulate(BELADY, 4, "FIFO") == 10, "FIFO では、枠を増やしたのにフォールトが増えることがある"


def test_2_LRUとOPT():
    P = load("pagesim")
    assert [P.simulate(BELADY, k, "LRU") for k in (3, 4)] == [10, 8]
    assert [P.simulate(BELADY, k, "OPT") for k in (3, 4)] == [7, 6]
    assert P.simulate([], 3) == 0
    assert P.simulate([7, 7, 7], 1) == 1


def test_3_くらべる():
    P = load("pagesim")
    rng = random.Random(3)
    refs = [rng.choice(range(12)) if rng.random() < 0.3 else rng.choice(range(4)) for _ in range(500)]
    for k in range(1, 13):
        opt = P.simulate(refs, k, "OPT")
        assert opt <= P.simulate(refs, k, "LRU") and opt <= P.simulate(refs, k, "FIFO"), "OPT がいちばん少ない"
    curve = P.fault_curve(refs, 12, "LRU")
    assert len(curve) == 12 and all(a >= b for a, b in zip(curve, curve[1:])), "LRU は、枠を増やしてもフォールトが増えない"
    assert curve[-1] == len(set(refs))
    try:
        P.simulate(refs, 3, "RANDOM")
    except ValueError:
        pass
    else:
        raise AssertionError("知らない方法は ValueError")
