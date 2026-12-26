"""A01-DATA-005-H2 模範解答：予測と、その確かめ方、外れた日、キャンペーンの効果。"""

from datetime import timedelta
from statistics import median

from decompose import decompose, window_sum


def naive(xs, h):
    """最後の値を、そのまま先に延ばす。"""
    return [xs[-1]] * h


def seasonal_naive(xs, period, h):
    """1 つ前の季節の、同じ位置の値。"""
    return [xs[len(xs) - period + (i % period)] for i in range(h)]


def weekday_trend(xs, h, period=7, fit=56):
    """曜日の波（かけ算）を外し、最後の fit 日に直線を当てて延ばし、曜日の波を戻す。"""
    pat = decompose(xs, period, "multiplicative")["pattern"]
    n = len(xs)
    ys = [xs[i] / pat[i % period] for i in range(n - fit, n)]
    ts = list(range(n - fit, n))
    mt, my = sum(ts) / fit, sum(ys) / fit
    b = sum((t - mt) * (y - my) for t, y in zip(ts, ys)) / sum((t - mt) ** 2 for t in ts)
    a = my - b * mt
    return [(a + b * t) * pat[t % period] for t in range(n, n + h)]


def backtest(xs, forecaster, h, origins):
    """origins のそれぞれで、その日より前だけで予測し、(MAE, MAPE) を返す。"""
    abs_err, pct_err = [], []
    for o in origins:
        f = forecaster(xs[:o], h)
        for p, a in zip(f, xs[o:o + h]):
            abs_err.append(abs(p - a))
            pct_err.append(abs(p - a) / a)
    return sum(abs_err) / len(abs_err), sum(pct_err) / len(pct_err)


def robust_anomalies(values, k=3.5):
    """中央値と MAD（×1.4826）で、k より外れた位置のリスト。None は飛ばす。"""
    idx = [i for i, v in enumerate(values) if v is not None]
    vs = [values[i] for i in idx]
    med = median(vs)
    mad = median(abs(v - med) for v in vs) * 1.4826
    return [i for i in idx if abs(values[i] - med) > k * mad]


def yoy_growth(dates, xs, start, end, lag=364):
    """start〜end の合計と、lag 日前の同じ長さの合計の比 − 1。364 日なら曜日がそろう。"""
    d = timedelta(days=lag)
    return window_sum(dates, xs, start, end) / window_sum(dates, xs, start - d, end - d) - 1


def campaign_effect(dates, xs, test, control, lag=364):
    """(test の伸び ＋ 1) ÷ (control の伸び ＋ 1) − 1。前の年と比べた伸びの差で、効果を見積もる。"""
    gt = yoy_growth(dates, xs, *test, lag=lag)
    gc = yoy_growth(dates, xs, *control, lag=lag)
    return (1 + gt) / (1 + gc) - 1


def fill_from_neighbors(xs, positions, period=7):
    """positions の値を、1 つ前と 1 つ後の季節の同じ位置の平均に置きかえた、新しいリスト。"""
    ys = list(xs)
    for i in positions:
        ys[i] = (xs[i - period] + xs[i + period]) / 2
    return ys
