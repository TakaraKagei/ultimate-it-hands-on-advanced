"""A01-AIML-009-H1 のチェック内容。"""

import numpy as np

from helpers import load

Z = np.array([2.0, 1.0, 0.5, 0.0, -1.0])


def test_1_温度():
    m = load("sampling")
    p1 = m.probs(Z, 1.0)
    want = np.exp(Z) / np.exp(Z).sum()
    assert np.allclose(p1, want), "温度1は、ふつうの softmax のはずです"
    assert m.probs(Z, 0.5).max() > p1.max() > m.probs(Z, 2.0).max(), "温度が低いほど、いちばん大きい確率が大きくなるはずです"
    assert np.allclose(m.probs(Z, 2.0), np.exp(Z / 2) / np.exp(Z / 2).sum()), "logits を温度で割ってから softmax しよう"
    assert np.array_equal(m.probs(Z, 0), [1, 0, 0, 0, 0]), "温度0は、いちばん大きいものだけ1にしよう"
    assert np.allclose(m.probs(np.array([1000.0, 999.0]), 1.0).sum(), 1), "大きな logits でも、あふれないように"


def test_2_top_k():
    m = load("sampling")
    p = np.array([0.1, 0.4, 0.2, 0.3])
    assert np.allclose(m.top_k(p, 2), [0, 4 / 7, 0, 3 / 7]), "上位2つだけ残して、合計1にし直そう"
    assert np.allclose(m.top_k(p, 10), p), "k が数より多ければ、全部残るはずです"


def test_3_top_p():
    m = load("sampling")
    p = np.array([0.15, 0.5, 0.05, 0.3])
    assert np.allclose(m.top_p(p, 0.7), [0, 0.625, 0, 0.375]), "0.5＋0.3 で0.7以上になるので、2つ残るはずです"
    assert np.allclose(m.top_p(p, 0.9), [0.15 / 0.95, 0.5 / 0.95, 0, 0.3 / 0.95]), "0.9なら3つ残るはずです"
    got = m.top_p(p, 0.3)
    assert np.allclose(got, [0, 1, 0, 0]), f"いちばん高いトークンだけで足りるときも、それは残すはずです：{got}"


def test_4_選ぶ():
    m = load("sampling")
    rng = np.random.default_rng(0)
    assert all(m.choose(Z, rng, temperature=0) == 0 for _ in range(20)), "温度0は、いつもいちばん大きいものを選ぶはずです"
    assert all(m.choose(Z, rng, k=1) == 0 for _ in range(20))
    picks = [m.choose(Z, rng, temperature=5.0, k=2) for _ in range(300)]
    assert set(picks) == {0, 1}, "温度を上げても、top-k で残した2つからしか選ばないはずです"
    counts = np.bincount([m.choose(Z, rng) for _ in range(4000)], minlength=5) / 4000
    assert np.allclose(counts, m.probs(Z, 1.0), atol=0.03), f"確率のとおりに選ぼう：{counts.round(3)}"
