"""A01-DATA-005-H1 模範解答：時系列を、伸び・季節の波・残りに分ける（古典的な分解）。"""

import csv
from datetime import date


def load(path):
    """(日付のリスト, 注文数のリスト)"""
    dates, xs = [], []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            dates.append(date.fromisoformat(r["date"]))
            xs.append(int(r["orders"]))
    return dates, xs


def moving_average(xs, window):
    """中心の移動平均。window が偶数なら 2×window の移動平均。端の計算できないところは None。"""
    n = len(xs)
    out = [None] * n
    if window % 2:
        h = window // 2
        for i in range(h, n - h):
            out[i] = sum(xs[i - h:i + h + 1]) / window
    else:
        h = window // 2
        for i in range(h, n - h):
            out[i] = (sum(xs[i - h:i + h]) + sum(xs[i - h + 1:i + h + 1])) / (2 * window)
    return out


def decompose(xs, period, model="additive"):
    """{"trend", "seasonal", "remainder", "pattern"}。pattern は位置（i % period）ごとの季節の値。
    足し算なら合計 0、かけ算なら平均 1 にそろえる。trend が None のところは remainder も None。"""
    trend = moving_average(xs, period)
    mult = model == "multiplicative"
    sums, cnt = [0.0] * period, [0] * period
    for i, (x, t) in enumerate(zip(xs, trend)):
        if t is not None:
            sums[i % period] += x / t if mult else x - t
            cnt[i % period] += 1
    pattern = [s / c for s, c in zip(sums, cnt)]
    m = sum(pattern) / period
    pattern = [p / m for p in pattern] if mult else [p - m for p in pattern]
    seasonal = [pattern[i % period] for i in range(len(xs))]
    remainder = [None if t is None else (x / (t * s) if mult else x - t - s)
                 for x, t, s in zip(xs, trend, seasonal)]
    return {"trend": trend, "seasonal": seasonal, "remainder": remainder, "pattern": pattern}


def seasonally_adjust(xs, seasonal, model="additive"):
    """季節の波を取りのぞいた値。"""
    if model == "multiplicative":
        return [x / s for x, s in zip(xs, seasonal)]
    return [x - s for x, s in zip(xs, seasonal)]


def acf(xs, max_lag):
    """自己相関 [r0（=1）, r1, …, r_max_lag]。"""
    n = len(xs)
    m = sum(xs) / n
    d = [x - m for x in xs]
    c0 = sum(v * v for v in d)
    return [sum(d[i] * d[i + k] for i in range(n - k)) / c0 for k in range(max_lag + 1)]


def window_sum(dates, xs, start, end):
    """start〜end（両方を含む）の合計。"""
    return sum(x for d, x in zip(dates, xs) if start <= d <= end)
