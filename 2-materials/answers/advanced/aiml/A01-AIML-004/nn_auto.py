"""自動微分で、14章03の2層ニューラルネットの勾配を求める（A01-AIML-004-H2 の模範解答）。"""

import numpy as np

from autodiff import Value


def to_values(params: dict[str, np.ndarray]) -> dict[str, list]:
    """NumPy の配列を、同じ形の Value の入れ子のリストにする。"""
    def conv(x):
        return [conv(v) for v in x] if isinstance(x, list) else Value(x)
    return {k: conv(v.tolist()) for k, v in params.items()}


def loss_value(P: dict[str, list], X: np.ndarray, y: np.ndarray) -> Value:
    """1人ずつ順伝播して、交差エントロピーの平均を Value で返す。

    確率 p = σ(z) の交差エントロピーは、log(1 + e^z) − y·z と同じなので、割り算なしで書ける。
    """
    n_in, n_hidden = len(P["W1"]), len(P["b1"])
    total = Value(0.0)
    for xi, yi in zip(X, y):
        h = []
        for j in range(n_hidden):
            z1 = P["b1"][j]
            for i in range(n_in):
                z1 = z1 + P["W1"][i][j] * float(xi[i])
            h.append(z1.tanh())
        z2 = P["b2"][0]
        for j in range(n_hidden):
            z2 = z2 + h[j] * P["W2"][j][0]
        total = total + ((1 + z2.exp()).log() - float(yi) * z2)
    return total * (1 / len(y))


def auto_grads(params: dict[str, np.ndarray], X: np.ndarray, y: np.ndarray) -> dict[str, np.ndarray]:
    """自動微分で勾配を求め、params と同じ形の NumPy の配列で返す。"""
    P = to_values(params)
    loss_value(P, X, y).backward()

    def grads(x):
        return [grads(v) for v in x] if isinstance(x, list) else x.grad
    return {k: np.array(grads(v)).reshape(params[k].shape) for k, v in P.items()}
