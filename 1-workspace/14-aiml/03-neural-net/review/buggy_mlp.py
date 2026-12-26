"""後輩の山田さんが書いた、2層のニューラルネット（A01-AIML-003-R1 で調べる対象）。

「学習はするけど、なんだか遅いし、たまに変な結果になる」とのこと。
backward（誤差逆伝播）に誤りがあるかもしれません。gradcheck.py で確かめてみましょう。
"""

import numpy as np


def init(n_in, n_hidden, seed=0):
    rng = np.random.default_rng(seed)
    return {
        "W1": rng.normal(0, 1 / np.sqrt(n_in), (n_in, n_hidden)),
        "b1": np.zeros(n_hidden),
        "W2": rng.normal(0, 1 / np.sqrt(n_hidden), (n_hidden, 1)),
        "b2": np.zeros(1),
    }


def forward(params, X):
    z1 = X @ params["W1"] + params["b1"]
    h = np.tanh(z1)
    z2 = h @ params["W2"] + params["b2"]
    p = 1 / (1 + np.exp(-z2[:, 0]))
    return p, {"X": X, "z1": z1, "h": h, "p": p}


def loss(p, y):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def backward(params, cache, y):
    X, z1, h, p = cache["X"], cache["z1"], cache["h"], cache["p"]
    dz2 = (p - y)[:, None]
    dW2 = h.T @ dz2
    db2 = dz2.sum(axis=0)
    dh = dz2 @ params["W2"].T
    dz1 = dh * (1 - z1 ** 2)
    dW1 = X.T @ dz1
    db1 = dz1.sum(axis=0)
    return {"W1": dW1, "b1": db1, "W2": dW2, "b2": db2}
