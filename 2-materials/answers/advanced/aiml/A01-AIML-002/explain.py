"""どの列が効いているか・どう効いているか（A01-AIML-002-H1 の模範解答）。

どの関数も、予測する関数 predict(X) だけを使う。モデルの中身は見ない。
"""

import numpy as np


def mae(y, p):
    return float(np.mean(np.abs(y - p)))


def permutation_importance(predict, X, y, rng, repeats=5):
    """列 j だけをシャッフルしたとき、平均絶対誤差がどれだけ増えるか。(平均, 標準偏差) を列ごとに返す。"""
    base = mae(y, predict(X))
    d = X.shape[1]
    inc = np.zeros((repeats, d))
    for j in range(d):
        for r in range(repeats):
            Z = X.copy()
            Z[:, j] = Z[rng.permutation(len(Z)), j]
            inc[r, j] = mae(y, predict(Z)) - base
    return inc.mean(0), inc.std(0)


def ice(predict, X, col, values):
    """各行の列 col を、values のそれぞれに置きかえたときの予測。(行数, len(values))"""
    n = len(X)
    Z = np.repeat(X[None, :, :], len(values), axis=0).reshape(-1, X.shape[1]).copy()
    Z[:, col] = np.repeat(np.asarray(values, dtype=float), n)
    return predict(Z).reshape(len(values), n).T


def partial_dependence(predict, X, col, values):
    """列 col を values のそれぞれにしたときの、予測の平均（部分依存）。"""
    return ice(predict, X, col, values).mean(0)
