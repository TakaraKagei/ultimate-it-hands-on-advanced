"""A01-DATA-005-H2 のチェック内容。"""

from datetime import date

from helpers import TARGET, load

CSV = TARGET / "fixtures" / "daily_orders.csv"
DEC, NOV = (date(2026, 12, 1), date(2026, 12, 25)), (date(2026, 11, 1), date(2026, 11, 25))


def test_1_簡単な予測():
    f = load("forecast")
    xs = list(range(1, 22))
    assert f.naive(xs, 3) == [21, 21, 21]
    assert f.seasonal_naive(xs, 7, 9) == [15, 16, 17, 18, 19, 20, 21, 15, 16]
    week = [90, 92, 94, 97, 105, 115, 107] * 12
    out = f.weekday_trend(week, 7, fit=28)
    assert all(abs(a - b) < 1e-6 for a, b in zip(out, week[:7])), "波だけなら、同じ波をくり返す"


def test_2_予測を確かめる():
    d, f = load("decompose"), load("forecast")
    ds, xs = d.load(CSV)
    n = ds.index(date(2026, 11, 30)) + 1
    origins = list(range(n - 7 * 20, n - 13, 7))
    got = {k: tuple(round(v, 4) for v in f.backtest(xs, fn, 14, origins)) for k, fn in (
        ("naive", f.naive), ("week", lambda x, h: f.seasonal_naive(x, 7, h)), ("trend", f.weekday_trend))}
    assert got == {"naive": (1388.2406, 0.0966), "week": (374.985, 0.0276), "trend": (322.2779, 0.0238)}
    assert f.backtest([1, 2, 3, 4], f.naive, 2, [2]) == (1.5, (1 / 3 + 2 / 4) / 2)


def test_3_外れた日():
    d, f = load("decompose"), load("forecast")
    ds, xs = d.load(CSV)
    r = d.decompose(xs, 7, "multiplicative")
    an = [str(ds[i]) for i in f.robust_anomalies(r["remainder"])]
    assert len(an) == 12 and "2026-03-14" in an and "2026-03-13" in an, "障害の日に、移動平均が引っぱられる"
    i = ds.index(date(2026, 3, 14))
    ys = f.fill_from_neighbors(xs, [i])
    assert ys[i] == (xs[i - 7] + xs[i + 7]) / 2 and xs[i] == 5211
    an2 = [str(ds[j]) for j in f.robust_anomalies(d.decompose(ys, 7, "multiplicative")["remainder"])]
    assert an2 == ["2024-12-24", "2024-12-25", "2024-12-26", "2025-12-24", "2025-12-25", "2025-12-26"]
    assert f.robust_anomalies([1, 1, 1, 1, 100, None]) == [4]


def test_4_キャンペーンの効果():
    d, f = load("decompose"), load("forecast")
    ds, xs = d.load(CSV)
    assert round(f.yoy_growth(ds, xs, *DEC), 4) == 0.1393 and round(f.yoy_growth(ds, xs, *NOV), 4) == 0.0869
    assert round(f.campaign_effect(ds, xs, DEC, NOV), 4) == 0.0482
    assert round(f.campaign_effect(ds, xs, DEC, NOV, lag=365), 4) == 0.0585, "365 日前とは曜日がずれる"
    p = f.campaign_effect(ds, xs, (date(2025, 12, 1), date(2025, 12, 25)), (date(2025, 11, 1), date(2025, 11, 25)))
    assert abs(p) < 0.005, "キャンペーンのない年は、ほぼ 0"
