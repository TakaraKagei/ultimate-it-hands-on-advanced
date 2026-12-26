"""A01-AIML-003-H1 のチェック内容。"""

import math

import numpy as np

from helpers import TARGET, load

DATA = TARGET / "data" / "customers.csv"


def numeric(m, params, X, y, key, eps=1e-5):
    g = np.zeros_like(params[key])
    for i in np.ndindex(params[key].shape):
        old = params[key][i]
        params[key][i] = old + eps
        up = m.loss(m.forward(params, X)[0], y)
        params[key][i] = old - eps
        down = m.loss(m.forward(params, X)[0], y)
        params[key][i] = old
        g[i] = (up - down) / (2 * eps)
    return g


def test_1_データを読んでそろえる():
    m = load("mlp")
    X, y = m.load(DATA)
    assert X.shape == (400, 2) and y.shape == (400,), f"X は (400, 2)、y は (400,) のはずですが、{X.shape} と {y.shape} でした"
    assert np.allclose(X.mean(axis=0), 0, atol=1e-9), "X の各列の平均は 0 にそろえるはずです"
    assert np.allclose(X.std(axis=0), 1, atol=1e-9), "X の各列の標準偏差は 1 にそろえるはずです"
    assert set(np.unique(y)) <= {0.0, 1.0}


def test_2_重みの形と再現性():
    m = load("mlp")
    a, b = m.init(2, 8, seed=3), m.init(2, 8, seed=3)
    shapes = {k: v.shape for k, v in a.items()}
    assert shapes == {"W1": (2, 8), "b1": (8,), "W2": (8, 1), "b2": (1,)}, f"重みの形が違います：{shapes}"
    assert all(np.array_equal(a[k], b[k]) for k in a), "同じ seed なら、同じ重みになるはずです"
    assert np.all(a["b1"] == 0) and np.all(a["b2"] == 0), "かたより（b1, b2）は 0 で始めよう"


def test_3_順伝播は確率を返す():
    m = load("mlp")
    X = np.array([[0.0, 0.0], [1.0, -1.0], [-2.0, 3.0]])
    p, _ = m.forward(m.init(2, 8, seed=0), X)
    assert p.shape == (3,), f"p の形は (3,) のはずですが、{p.shape} でした"
    assert np.all((p > 0) & (p < 1)), "p は 0 より大きく 1 より小さい確率のはずです（sigmoid）"


def test_4_交差エントロピー():
    m = load("mlp")
    got = m.loss(np.array([0.5, 0.5]), np.array([1.0, 0.0]))
    assert math.isclose(got, math.log(2), rel_tol=1e-9), f"p=0.5 のときの損失は log 2 ≈ 0.693 のはずですが、{got} でした"
    got = m.loss(np.array([0.0, 1.0]), np.array([1.0, 0.0]))
    assert math.isfinite(got) and got > 10, "p が 0 や 1 でも、損失は無限大にならず、大きな値になるはずです（clip しよう）"


def test_5_逆伝播の勾配が数値微分と合う():
    m = load("mlp")
    X, y = m.load(DATA)
    X, y = X[:40], y[:40]
    params = m.init(2, 8, seed=1)
    p, cache = m.forward(params, X)
    grads = m.backward(params, cache, y)
    for key in ["W1", "b1", "W2", "b2"]:
        num = numeric(m, params, X, y, key)
        err = np.max(np.abs(grads[key] - num) / np.maximum(1e-8, np.abs(grads[key]) + np.abs(num)))
        assert err < 1e-5, f"{key} の勾配が数値微分と合いません（相対誤差 {err:.2e}）。tanh の微分や、N で割るところを確かめよう"


def test_6_学習で損失が下がる():
    m = load("mlp")
    X, y = m.load(DATA)
    params, history = m.train(X, y)
    assert history[0] > 0.6 and history[-1] < 0.15, f"損失は 0.6 より大きい値から 0.15 未満まで下がるはずですが、{history[0]:.3f} → {history[-1]:.3f} でした"
    acc = m.accuracy(params, X, y)
    assert acc > 0.9, f"学習後の正解率は 90% を超えるはずですが、{acc:.1%} でした"
