"""後輩の山田さんが書いた、正解率とその範囲の計算（A01-AIML-011-R1 で調べる対象）。

「版3（自信がなければ断る）を、もっと強く断るようにしたら、正解率が85%を超えた！
しかも範囲の幅が0なので、まちがいなく良くなっています。すぐ本番に入れましょう」とのこと。
"""

import numpy as np


def accuracy(records, type=None):
    rs = [r for r in records if (type is None or r["type"] == type) and not r["refused"]]
    return sum(r["correct"] for r in rs) / len(rs)


def bootstrap_ci(values, n=2000, level=0.95, seed=0):
    v = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = np.array([rng.permutation(v).mean() for _ in range(n)])
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))
