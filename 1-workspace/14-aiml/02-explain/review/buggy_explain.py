"""後輩の山田さんが書いた、予測の説明（A01-AIML-002-R1 で調べる対象）。

「列の重要度を出すと、後ろの列ほど重要に見える。2回続けて計算すると、結果が変わる。
それに、1日の説明（寄与）を全部足しても、予測と基準の差に合わない」とのこと。
"""

import itertools

import numpy as np


def mae(y, p):
    return float(np.mean(np.abs(y - p)))


def permutation_importance(predict, X, y, rng, repeats=5):
    base = mae(y, predict(X))
    d = X.shape[1]
    inc = np.zeros((repeats, d))
    for j in range(d):
        for r in range(repeats):
            X[:, j] = X[rng.permutation(len(X)), j]
            inc[r, j] = mae(y, predict(X)) - base
    return inc.mean(0), inc.std(0)


def shapley(predict, x, background):
    d = len(x)
    subsets = [s for k in range(d + 1) for s in itertools.combinations(range(d), k)]
    m = len(background)
    Z = np.tile(background, (len(subsets), 1)).astype(float)
    for i, s in enumerate(subsets):
        if s:
            Z[i * m:(i + 1) * m, list(s)] = x[list(s)]
    v = dict(zip(subsets, predict(Z).reshape(len(subsets), m).mean(1)))
    phi = np.zeros(d)
    for s, val in v.items():
        for j in range(d):
            if j not in s:
                phi[j] += (v[tuple(sorted(s + (j,)))] - val) / 2 ** (d - 1)
    return phi, v[()]
