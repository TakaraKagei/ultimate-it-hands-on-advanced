"""A01-DATA-005-H1 のチェック内容。"""

from datetime import date

from helpers import TARGET, load

CSV = TARGET / "fixtures" / "daily_orders.csv"


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol


def test_1_読みこみと移動平均():
    d = load("decompose")
    ds, xs = d.load(CSV)
    assert len(xs) == 1090 and ds[0] == date(2024, 1, 1) and xs[0] == 9661
    assert d.moving_average([1, 2, 3, 4, 5], 3) == [None, 2, 3, 4, None]
    ma = d.moving_average([1, 2, 3, 4, 5, 6, 7], 4)
    assert ma[:2] == [None, None] and ma[-2:] == [None, None]
    assert close(ma[2], 3.0) and close(ma[4], 5.0), "偶数の窓は 2×窓 の移動平均"
    assert close(d.moving_average([0, 0, 8, 0, 0, 0, 0], 4)[4], 1.0), "端の 2 つは重み 1/8"


def test_2_分解():
    d = load("decompose")
    _, xs = d.load(CSV)
    r = d.decompose(xs, 7, "multiplicative")
    assert [round(p, 4) for p in r["pattern"]] == [0.9018, 0.9226, 0.9415, 0.9689, 1.0474, 1.1468, 1.071]
    assert r["trend"][:3] == [None] * 3 and r["remainder"][-3:] == [None] * 3
    assert close(sum(r["pattern"]) / 7, 1.0)
    a = d.decompose(xs, 7)
    assert [round(p) for p in a["pattern"]] == [-1179, -931, -701, -369, 572, 1756, 852]
    assert close(sum(a["pattern"]), 0.0, 1e-6)
    i = 100
    assert close(a["trend"][i] + a["seasonal"][i] + a["remainder"][i], xs[i])


def test_3_季節の調整と合計():
    d = load("decompose")
    ds, xs = d.load(CSV)
    r = d.decompose(xs, 7, "multiplicative")
    adj = d.seasonally_adjust(xs, r["seasonal"], "multiplicative")
    rate = lambda y: d.window_sum(ds, adj, date(y, 12, 1), date(y, 12, 25)) / d.window_sum(ds, adj, date(y, 11, 1), date(y, 11, 25)) - 1
    assert [round(rate(y), 4) for y in (2024, 2025, 2026)] == [0.0896, 0.0915, 0.1391]
    assert d.seasonally_adjust([10, 20], [2, 5]) == [8, 15]
    assert d.window_sum(ds, xs, date(2026, 12, 1), date(2026, 12, 25)) == 412199


def test_4_自己相関():
    d = load("decompose")
    _, xs = d.load(CSV)
    a = d.acf(xs, 14)
    assert len(a) == 15 and close(a[0], 1.0)
    assert [round(v, 2) for v in a[6:9]] == [0.75, 0.89, 0.74], "7 日ずらすと、よく似る"
    assert a[7] > a[1] and a[14] > a[10]
