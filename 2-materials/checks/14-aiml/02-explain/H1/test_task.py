"""A01-AIML-002-H1 のチェック内容。"""

import numpy as np

from helpers import load


def data(n=300, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    return X, 2 * X[:, 0] + rng.normal(0, 0.1, n)


def test_1_シャッフルしたときの重要度():
    e = load("explain")
    X, y = data()
    X0 = X.copy()
    f = lambda Z: 2 * Z[:, 0]  # noqa: E731
    mu, sd = e.permutation_importance(f, X, y, np.random.default_rng(1), repeats=4)
    assert mu.shape == (3,) and sd.shape == (3,)
    assert mu[0] > 1.0, "使っている列をシャッフルすると、外れが増えるはず"
    assert np.allclose(mu[1:], 0) and np.allclose(sd[1:], 0), "使っていない列をシャッフルしても、外れは変わらないはず（前の列が、シャッフルされたまま残っていない？）"
    assert np.array_equal(X, X0), "渡された X を書きかえないようにしよう（コピーしてからシャッフル）"
    mu2, _ = e.permutation_importance(f, X, y, np.random.default_rng(1), repeats=4)
    assert np.allclose(mu, mu2), "同じ乱数なら、何度呼んでも同じ結果"


def test_2_部分依存():
    e = load("explain")
    X, _ = data()
    X0 = X.copy()
    f = lambda Z: Z[:, 0] + Z[:, 1] ** 2  # noqa: E731
    vals = np.array([-1.0, 0.0, 2.0])
    pd = e.partial_dependence(f, X, 1, vals)
    assert np.allclose(pd, X[:, 0].mean() + vals ** 2), "列1を各値にしたときの、予測の平均"
    assert np.array_equal(X, X0), "渡された X を書きかえないようにしよう"


def test_3_ICE():
    e = load("explain")
    X, _ = data(50)
    f = lambda Z: Z[:, 0] * Z[:, 2]  # noqa: E731
    vals = np.array([0.0, 1.0, 3.0])
    c = e.ice(f, X, 2, vals)
    assert c.shape == (50, 3), "ICE は（行数, 値の数）"
    assert np.allclose(c, X[:, [0]] * vals[None, :]), "行ごとに、列2だけを各値に置きかえた予測"
    assert np.allclose(e.partial_dependence(f, X, 2, vals), c.mean(0)), "部分依存は、ICE の平均"
