"""測った値から、増え方を見積もる（A01-PROG-004-H2 の模範解答）。"""

import math
import statistics

MODELS = {
    "1": lambda n: 1.0,
    "log n": lambda n: math.log2(n),
    "n": lambda n: float(n),
    "n log n": lambda n: n * math.log2(n),
    "n^2": lambda n: float(n) * n,
}


def _check(ns, vs):
    if len(ns) != len(vs) or len(ns) < 2:
        raise ValueError("同じ数の値が2つ以上要る")
    if min(ns) <= 1 or min(vs) <= 0:
        raise ValueError("n は1より大きく、値は正")


def doubling(ns, vs):
    """となりどうしの比（後ろ ÷ 前）。"""
    _check(ns, vs)
    return [b / a for a, b in zip(vs, vs[1:])]


def slope(ns, vs):
    """log n と log 値 の、最小二乗の直線の傾き。"""
    _check(ns, vs)
    xs = [math.log(n) for n in ns]
    ys = [math.log(v) for v in vs]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("n がみな同じ")
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def guess(ns, vs):
    """値 ÷ モデル の比のばらつき（標準偏差 ÷ 平均）がいちばん小さいモデルの名前。"""
    _check(ns, vs)
    best, name = None, None
    for key, f in MODELS.items():
        r = [v / f(n) for n, v in zip(ns, vs)]
        cv = statistics.pstdev(r) / statistics.fmean(r)
        if best is None or cv < best:
            best, name = cv, key
    return name
