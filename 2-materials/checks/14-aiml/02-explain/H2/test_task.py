"""A01-AIML-002-H2 のチェック内容。"""

import numpy as np

from helpers import load


def test_1_直線のモデル():
    s = load("shapley")
    rng = np.random.default_rng(0)
    bg = rng.normal(size=(40, 4))
    w = np.array([2.0, -1.0, 0.5, 0.0])
    f = lambda Z: Z @ w + 3  # noqa: E731
    x = np.array([1.0, 2.0, -1.0, 5.0])
    phi, base = s.shapley(f, x, bg)
    assert np.isclose(base, f(bg).mean()), "基準の値は、背景の行の予測の平均（どの列も x にしないとき）"
    assert np.allclose(phi, w * (x - bg.mean(0))), "直線のモデルなら、寄与は 重み ×（x − 背景の平均）になるはず"
    assert np.isclose(phi[3], 0), "使っていない列の寄与は0"


def test_2_掛け算のモデル():
    s = load("shapley")
    f = lambda Z: Z[:, 0] * Z[:, 1] * Z[:, 2]  # noqa: E731
    phi, base = s.shapley(f, np.ones(3), np.zeros((1, 3)))
    assert np.isclose(base, 0)
    assert np.allclose(phi, 1 / 3), "3つの列がそろって初めて1になるなら、3等分（1/3ずつ）。重みを確かめよう"


def test_3_合計は予測と基準の差():
    s = load("shapley")
    rng = np.random.default_rng(1)
    W = rng.normal(size=(5, 3))
    f = lambda Z: np.tanh(Z @ W).sum(1) + Z[:, 0] * Z[:, 4]  # noqa: E731
    bg = rng.normal(size=(30, 5))
    x = rng.normal(size=5)
    phi, base = s.shapley(f, x, bg)
    assert phi.shape == (5,)
    assert np.isclose(base + phi.sum(), f(x[None, :])[0]), "基準 ＋ 寄与の合計 ＝ その行の予測、になるはず"
