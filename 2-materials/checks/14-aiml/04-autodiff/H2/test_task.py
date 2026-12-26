"""A01-AIML-004-H2 のチェック内容。答えは、14章03と同じ式で手書きした逆伝播と比べる。"""

import numpy as np

from helpers import load


def reference(params, X, y):
    h = np.tanh(X @ params["W1"] + params["b1"])
    p = 1 / (1 + np.exp(-(h @ params["W2"] + params["b2"])[:, 0]))
    loss = float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    dz2 = ((p - y) / len(y))[:, None]
    dz1 = (dz2 @ params["W2"].T) * (1 - h ** 2)
    return loss, {"W1": X.T @ dz1, "b1": dz1.sum(0), "W2": h.T @ dz2, "b2": dz2.sum(0)}


def case(seed=0, n=30, hidden=5):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 2))
    y = (X[:, 0] ** 2 + X[:, 1] > 0.5).astype(float)
    params = {"W1": rng.normal(size=(2, hidden)), "b1": rng.normal(size=hidden) * 0.1,
              "W2": rng.normal(size=(hidden, 1)), "b2": rng.normal(size=1) * 0.1}
    return params, X, y


def test_1_Valueの入れ子に変える():
    m = load("nn_auto")
    params, _, _ = case()
    P = m.to_values(params)
    assert set(P) == {"W1", "b1", "W2", "b2"}
    assert len(P["W1"]) == 2 and len(P["W1"][0]) == 5, "W1 は 2行 × 5列 の入れ子のリストのはずです"
    assert len(P["b1"]) == 5 and len(P["W2"]) == 5 and len(P["W2"][0]) == 1 and len(P["b2"]) == 1
    assert abs(P["W1"][1][3].data - params["W1"][1, 3]) < 1e-12, "W1[1][3] の値が、元の配列と違います"
    assert type(P["b2"][0]).__name__ == "Value", "中身は Value にしよう"


def test_2_損失の値():
    m = load("nn_auto")
    params, X, y = case()
    want, _ = reference(params, X, y)
    got = m.loss_value(m.to_values(params), X, y)
    assert abs(got.data - want) < 1e-9, f"損失は {want:.6f} のはずですが、{got.data:.6f} でした"


def test_3_勾配が手書きの逆伝播と一致する():
    m = load("nn_auto")
    params, X, y = case(seed=1)
    _, want = reference(params, X, y)
    got = m.auto_grads(params, X, y)
    for k in want:
        assert isinstance(got[k], np.ndarray) and got[k].shape == params[k].shape, \
            f"{k} の勾配は、形 {params[k].shape} の NumPy の配列で返そう"
        err = float(np.max(np.abs(got[k] - want[k])))
        assert err < 1e-9, f"{k} の勾配が、手書きの逆伝播と合いません（いちばん大きな差 {err:.2e}）"


def test_4_隠れ層の数が変わっても動く():
    m = load("nn_auto")
    params, X, y = case(seed=2, n=12, hidden=3)
    _, want = reference(params, X, y)
    got = m.auto_grads(params, X, y)
    assert all(float(np.max(np.abs(got[k] - want[k]))) < 1e-9 for k in want), "隠れ層が3つのときも、勾配が合うようにしよう"
