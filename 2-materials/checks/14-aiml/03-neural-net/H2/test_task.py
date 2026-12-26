"""A01-AIML-003-H2 のチェック内容。正しい mlp と、誤りのある mlp を、このテストの中に用意して試す。"""

import types

import numpy as np

from helpers import load


def make_mlp(bug: bool):
    def forward(params, X):
        h = np.tanh(X @ params["W1"] + params["b1"])
        p = 1 / (1 + np.exp(-(h @ params["W2"] + params["b2"])[:, 0]))
        return p, {"X": X, "h": h, "p": p}

    def loss(p, y):
        p = np.clip(p, 1e-12, 1 - 1e-12)
        return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))

    def backward(params, cache, y):
        X, h, p = cache["X"], cache["h"], cache["p"]
        dz2 = ((p - y) / (1 if bug else len(y)))[:, None]
        dh = dz2 @ params["W2"].T
        dz1 = dh * (1 - h ** 2)
        return {"W1": X.T @ dz1, "b1": dz1.sum(0), "W2": h.T @ dz2, "b2": dz2.sum(0)}

    return types.SimpleNamespace(forward=forward, loss=loss, backward=backward)


def data():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(30, 2))
    y = (X[:, 0] * X[:, 1] > 0).astype(float)
    params = {"W1": rng.normal(size=(2, 5)), "b1": rng.normal(size=5) * 0.1,
              "W2": rng.normal(size=(5, 1)), "b2": np.zeros(1)}
    return X, y, params


def test_1_数値微分():
    m = load("gradcheck")
    params = {"w": np.array([1.0, -2.0, 0.5])}
    g = m.numerical_grad(lambda: float(np.sum(params["w"] ** 2)), params, "w")
    assert np.allclose(g, [2.0, -4.0, 1.0], atol=1e-6), f"w² の和の勾配は 2w = [2, -4, 1] のはずですが、{g} でした"


def test_2_値を元に戻す():
    m = load("gradcheck")
    params = {"w": np.array([[1.0, 2.0], [3.0, 4.0]])}
    before = params["w"].copy()
    m.numerical_grad(lambda: float(np.sum(params["w"] ** 3)), params, "w")
    assert np.array_equal(params["w"], before), "数値微分のあとは、パラメータを元の値に戻しておこう"


def test_3_相対誤差():
    m = load("gradcheck")
    assert m.relative_error(np.array([1.0, 2.0]), np.array([1.0, 2.0])) == 0
    assert m.relative_error(np.zeros(3), np.zeros(3)) == 0, "両方0のときに、0で割ってしまわないようにしよう"
    got = m.relative_error(np.array([1.0]), np.array([1.1]))
    assert abs(got - 0.1 / 2.1) < 1e-9, f"1 と 1.1 の相対誤差は 0.1 / 2.1 ≈ 0.0476 のはずですが、{got} でした"


def test_4_正しい逆伝播は合格する():
    m = load("gradcheck")
    X, y, params = data()
    errs = m.check(make_mlp(bug=False), X, y, params)
    assert set(errs) == {"W1", "b1", "W2", "b2"}, f"パラメータごとの相対誤差を返そう：{errs}"
    assert max(errs.values()) < 1e-6, f"正しい逆伝播なのに、相対誤差が大きすぎます：{errs}"


def test_5_誤りのある逆伝播を見つける():
    m = load("gradcheck")
    X, y, params = data()
    errs = m.check(make_mlp(bug=True), X, y, params)
    assert min(errs.values()) > 0.5, f"N で割り忘れた逆伝播では、どのパラメータも相対誤差が大きくなるはずです：{errs}"
