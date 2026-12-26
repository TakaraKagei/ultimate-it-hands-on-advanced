"""1つの予測を、列ごとの寄与に分ける（A01-AIML-002-H2 の模範解答）。"""

import itertools
from math import factorial

import numpy as np


def coalition_values(predict, x, background):
    """全部の列の組 S について、v(S) ＝「S の列だけ x の値にし、残りは背景の行の値のままにした予測」の平均。

    {S（列の番号のタプル）: v(S)} を返す。
    """
    d = len(x)
    subsets = [s for k in range(d + 1) for s in itertools.combinations(range(d), k)]
    m = len(background)
    Z = np.tile(background, (len(subsets), 1)).astype(float)
    for i, s in enumerate(subsets):
        if s:
            Z[i * m:(i + 1) * m, list(s)] = x[list(s)]
    v = predict(Z).reshape(len(subsets), m).mean(1)
    return dict(zip(subsets, v))


def shapley(predict, x, background):
    """シャープレイ値：列 j を「入れる前と後の差」を、入れる順番すべてで平均したもの。

    (列ごとの寄与, 基準の値 v(空)) を返す。基準 ＋ 寄与の合計 ＝ predict(x)。
    """
    d = len(x)
    v = coalition_values(predict, x, background)
    phi = np.zeros(d)
    for s, val in v.items():
        k = len(s)
        for j in range(d):
            if j in s:
                continue
            w = factorial(k) * factorial(d - k - 1) / factorial(d)
            phi[j] += w * (v[tuple(sorted(s + (j,)))] - val)
    return phi, v[()]
