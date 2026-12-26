"""A01-AIML-007-H2 のチェック内容。"""

import random

import numpy as np

from helpers import load


def problems(n, seed=0):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        items = rng.sample(range(8), 5)
        prices = [rng.randrange(10) for _ in items]
        q = rng.randrange(5)
        out.append(([("pair", i, p) for i, p in zip(items, prices)] + [("query", items[q])], prices[q], q))
    return out


def test_1_ベクトルにする():
    m = load("lookup")
    X = m.embed([("pair", 2, 7), ("query", 5)])
    assert X.shape == (2, 27)
    assert X[0, 2] == 1 and X[0, 8 + 7] == 1 and X[0].sum() == 2, "「商品=値段」は、0〜7の商品と、8〜17の値段に1を立てよう"
    assert X[1, 18] == 1 and X[1, 19 + 5] == 1 and X[1].sum() == 2, "質問は、18と、19〜26の商品に1を立てよう"


def test_2_重みの形():
    m = load("lookup")
    W = m.make_weights(10.0)
    assert W["W_q"].shape == (27, 8) and W["W_k"].shape == (27, 8) and W["W_v"].shape == (27, 10), \
        "W_q・W_k は (27, 8)、W_v は (27, 10) のはずです"


def test_3_学習なしで全問正解():
    m = load("lookup")
    W = m.make_weights(10.0)
    wrong = [(seq, a, m.answer(seq, W)[0]) for seq, a, _ in problems(300)]
    wrong = [x for x in wrong if x[1] != x[2]]
    assert not wrong, f"300問のうち {len(wrong)} 問まちがえました。例：{wrong[0]}"


def test_4_正しい行を見ている():
    m = load("lookup")
    W = m.make_weights(10.0)
    for seq, _, q in problems(100, seed=1):
        _, w = m.answer(seq, W)
        assert w.shape == (6,) and np.isclose(w.sum(), 1)
        assert w[q] > 0.8, f"正しい行への重みは0.8より大きいはずですが、{w[q]:.3f} でした"
        assert w[-1] < 0.1, "質問自身は、見なくてよいはずです（質問の商品は、K に入れない）"


def test_5_scaleで鋭さが変わる():
    m = load("lookup")
    seq, _, q = problems(1, seed=2)[0]
    w1 = m.answer(seq, m.make_weights(1.0))[1][q]
    w10 = m.answer(seq, m.make_weights(10.0))[1][q]
    assert w10 > w1, f"scale を大きくすると、正しい行への重みは大きくなるはずです：{w1:.3f} → {w10:.3f}"
