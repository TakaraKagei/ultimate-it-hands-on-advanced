"""A01-ARCH-001-H2 のチェック内容。"""

from helpers import load


def test_1_止まってよい時間():
    s = load("slo")
    assert abs(s.downtime_minutes(0.999) - 43.2) < 1e-6
    assert abs(s.downtime_minutes(0.9999, days=365) - 52.56) < 1e-6


def test_2_直列と並列():
    s = load("slo")
    assert abs(s.serial(0.9999, 0.999, 0.9995, 0.999) - 0.997402) < 1e-6
    assert abs(s.parallel(0.99, 0.99) - 0.9999) < 1e-12
    assert s.serial() == 1.0


def test_3_どれかが遅い確率():
    s = load("slo")
    assert abs(s.p_any_slow(0.01, 1) - 0.01) < 1e-12
    assert abs(s.p_any_slow(0.01, 20) - 0.182093) < 1e-6
    assert s.p_any_slow(0, 100) == 0


def test_4_ファンアウトの予測():
    s = load("slo")
    single = [10] * 99 + [200]
    one = s.fanout_predict(single, 1, trials=4000, seed=1)
    many = s.fanout_predict(single, 20, trials=4000, seed=1)
    assert one["p50"] == 10 and many["p50"] == 10, "p50 は 10 のはずです"
    assert many["p99"] == 200, "20 個同時なら、遅い 200 に当たる回が 1% を大きく超えます"
    rare = [10] * 999 + [200]
    assert s.fanout_predict(rare, 1, trials=4000, seed=1)["p99"] == 10, "1 個なら、0.1% の遅さは p99 に出ません"
    assert s.fanout_predict(rare, 20, trials=4000, seed=1)["p99"] == 200, "20 個同時なら、約 2% が遅くなり p99 に出ます"


def test_5_残りのバジェット():
    s = load("slo")
    assert abs(s.budget_left(0.999, 30, 21.6) - 0.5) < 1e-9
    assert s.budget_left(0.999, 30, 60) < 0
