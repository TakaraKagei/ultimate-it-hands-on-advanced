"""NumPyだけで、2層のニューラルネットを作る（A01-AIML-003-H1 の模範解答）。

入力（2つの特徴）→ 隠れ層（tanh）→ 出力（sigmoid で「リピートする確率」）。
"""

import csv
from pathlib import Path

import numpy as np


def load(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """CSVを読み、特徴 X（N×2、平均0・標準偏差1にそろえる）とラベル y（N）を返す。"""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    X = np.array([[float(r["visits"]), float(r["days"])] for r in rows])
    y = np.array([float(r["reorder"]) for r in rows])
    X = (X - X.mean(axis=0)) / X.std(axis=0)
    return X, y


def init(n_in: int, n_hidden: int, seed: int = 0) -> dict[str, np.ndarray]:
    """重みを小さな乱数で、かたよりを0で用意する。"""
    rng = np.random.default_rng(seed)
    return {
        "W1": rng.normal(0, 1 / np.sqrt(n_in), (n_in, n_hidden)),
        "b1": np.zeros(n_hidden),
        "W2": rng.normal(0, 1 / np.sqrt(n_hidden), (n_hidden, 1)),
        "b2": np.zeros(1),
    }


def forward(params: dict, X: np.ndarray) -> tuple[np.ndarray, dict]:
    """順伝播。確率 p（N）と、逆伝播で使う途中の値 cache を返す。"""
    z1 = X @ params["W1"] + params["b1"]
    h = np.tanh(z1)
    z2 = h @ params["W2"] + params["b2"]
    p = 1 / (1 + np.exp(-z2[:, 0]))
    return p, {"X": X, "h": h, "p": p}


def loss(p: np.ndarray, y: np.ndarray) -> float:
    """交差エントロピーの平均。log(0) を避けるため、p を少しだけ内側に寄せる。"""
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def backward(params: dict, cache: dict, y: np.ndarray) -> dict[str, np.ndarray]:
    """誤差逆伝播。loss を各パラメータで微分した値（勾配）を返す。"""
    X, h, p = cache["X"], cache["h"], cache["p"]
    n = len(y)
    dz2 = ((p - y) / n)[:, None]          # sigmoid＋交差エントロピーをまとめて微分すると p − y
    dW2 = h.T @ dz2
    db2 = dz2.sum(axis=0)
    dh = dz2 @ params["W2"].T
    dz1 = dh * (1 - h ** 2)               # tanh の微分は 1 − tanh²
    dW1 = X.T @ dz1
    db1 = dz1.sum(axis=0)
    return {"W1": dW1, "b1": db1, "W2": dW2, "b2": db2}


def train(X, y, *, n_hidden=8, lr=0.5, steps=2000, seed=0, every=0, callback=None) -> tuple[dict, list[float]]:
    """勾配降下法で学習する。損失の記録を返す。every>0 なら、その間隔で callback(step, params) を呼ぶ。"""
    params = init(X.shape[1], n_hidden, seed)
    history = []
    for step in range(steps + 1):
        p, cache = forward(params, X)
        history.append(loss(p, y))
        if every and callback and step % every == 0:
            callback(step, params)
        if step == steps:
            break
        grads = backward(params, cache, y)
        for k in params:
            params[k] -= lr * grads[k]
    return params, history


def accuracy(params: dict, X: np.ndarray, y: np.ndarray) -> float:
    p, _ = forward(params, X)
    return float(np.mean((p >= 0.5) == (y == 1)))


if __name__ == "__main__":
    X, y = load(Path(__file__).parent / "data" / "customers.csv")
    params, hist = train(X, y)
    print(f"損失 {hist[0]:.3f} → {hist[-1]:.3f}、正解率 {accuracy(params, X, y):.1%}")
