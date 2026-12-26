"""誤差逆伝播で求めた勾配を、数値微分で確かめる（A01-AIML-003-H2 の模範解答）。"""

import numpy as np


def numerical_grad(f, params: dict, key: str, eps: float = 1e-5) -> np.ndarray:
    """params[key] の各要素を、少しだけ増やした・減らしたときの f の変化から、勾配を求める（中心差分）。"""
    x = params[key]
    grad = np.zeros_like(x)
    it = np.nditer(x, flags=["multi_index"])
    for _ in it:
        i = it.multi_index
        old = x[i]
        x[i] = old + eps
        up = f()
        x[i] = old - eps
        down = f()
        x[i] = old
        grad[i] = (up - down) / (2 * eps)
    return grad


def relative_error(a: np.ndarray, b: np.ndarray) -> float:
    """2つの勾配の違いの大きさ（相対誤差）。両方が0に近いときに割り算で暴れないよう、小さな数を足す。"""
    return float(np.max(np.abs(a - b) / np.maximum(1e-8, np.abs(a) + np.abs(b))))


def check(mlp, X, y, params, eps: float = 1e-5) -> dict[str, float]:
    """mlp モジュールの backward が正しいかを、パラメータごとの相対誤差で返す。"""
    p, cache = mlp.forward(params, X)
    analytic = mlp.backward(params, cache, y)

    def f():
        return mlp.loss(mlp.forward(params, X)[0], y)

    return {k: relative_error(analytic[k], numerical_grad(f, params, k, eps)) for k in params}
