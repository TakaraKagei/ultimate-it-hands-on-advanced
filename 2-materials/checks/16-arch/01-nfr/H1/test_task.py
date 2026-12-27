"""A01-ARCH-001-H1 のチェック内容。"""

from helpers import TARGET, load

F = TARGET / "fixtures"


def test_1_一日の頼み():
    e = load("estimate")
    a = e.load_assumptions(F / "assumptions.json")
    assert e.daily_requests(a) == 1416000
    assert abs(e.avg_rps(1416000) - 16.39) < 0.01


def test_2_パーセンタイル():
    e = load("estimate")
    v = list(range(1, 101))
    assert e.percentile(v, 50) == 50 and e.percentile(v, 99) == 99 and e.percentile(v, 100) == 100
    assert e.percentile([5, 1, 3], 50) == 3
    try:
        e.percentile([], 50)
    except ValueError:
        return
    raise AssertionError("空のときは ValueError にしてください")


def test_3_山の高さ():
    e = load("estimate")
    m = e.load_series(F / "requests_per_min.csv")
    s = e.load_series(F / "noon_per_sec.csv")
    assert len(m) == 1440 and len(s) == 3600
    assert abs(e.peak_rps(m, 60) - 141.25) < 0.01
    assert e.peak_rps(s, 1) == 1245


def test_4_保存する量():
    e = load("estimate")
    a = e.load_assumptions(F / "assumptions.json")
    b = e.storage_bytes(a)
    assert abs(b - 2.2e12) < 0.05e12, f"{b:.3e}"
    assert abs(e.storage_bytes(a, years=1) * 3 - b) < 1


def test_5_台数():
    e = load("estimate")
    assert e.servers_needed(141.25, 400) == 2
    assert e.servers_needed(1245, 400) == 7
    assert e.servers_needed(240, 400) == 2 and e.servers_needed(241, 400) == 3
    assert e.servers_needed(100, 400, target_util=1.0, spare=0) == 1
