"""ハイパーパラメータの探し方と、正直な評価（A01-AIML-001-H2 の模範解答）。"""

import itertools

import numpy as np

from sales import mae
from tree import GBDT


def kfold(n, k, rng):
    """行をシャッフルして k 個に分ける。[(学習の番号, 検証の番号), …]"""
    parts = np.array_split(rng.permutation(n), k)
    return [(np.sort(np.concatenate(parts[:i] + parts[i + 1:])), np.sort(parts[i])) for i in range(k)]


def time_splits(n, k, test_size):
    """時間の順に、過去で学習して、すぐあとの test_size 行で検証する（学習の範囲は、だんだん広がる）。"""
    out = []
    for i in range(k):
        end = n - (k - i) * test_size
        out.append((np.arange(0, end), np.arange(end, end + test_size)))
    return out


def cv_mae(params, X, y, splits):
    return float(np.mean([mae(y[va], GBDT(**params).fit(X[tr], y[tr]).predict(X[va])) for tr, va in splits]))


def grid(space):
    keys = list(space)
    return [dict(zip(keys, vals)) for vals in itertools.product(*(space[k] for k in keys))]


def random_configs(space, n, rng):
    """space の値：リストなら、その中から選ぶ。(小, 大) のタプルなら、対数で一様に選ぶ（両方が整数なら整数にする）。"""
    out = []
    for _ in range(n):
        c = {}
        for k, v in space.items():
            if isinstance(v, tuple):
                lo, hi = v
                x = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
                c[k] = int(round(x)) if isinstance(lo, int) and isinstance(hi, int) else x
            else:
                c[k] = v[int(rng.integers(len(v)))]
        out.append(c)
    return out


def search(configs, X, y, splits):
    """全部の設定を測り、(いちばん良い設定, その MAE, 全部の MAE) を返す。"""
    scores = [cv_mae(c, X, y, splits) for c in configs]
    i = int(np.argmin(scores))
    return configs[i], scores[i], scores


def nested_cv(configs, X, y, outer, inner):
    """外側の分け方ごとに、内側の分け方（inner(学習の行数) が返す）だけで設定を選び、外側の検証で測る。

    (外側の MAE のリスト, 選んだ設定のリスト) を返す。
    """
    maes, chosen = [], []
    for tr, va in outer:
        best, _, _ = search(configs, X[tr], y[tr], inner(len(tr)))
        maes.append(mae(y[va], GBDT(**best).fit(X[tr], y[tr]).predict(X[va])))
        chosen.append(best)
    return maes, chosen
