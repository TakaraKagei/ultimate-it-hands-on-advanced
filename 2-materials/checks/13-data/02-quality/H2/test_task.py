"""A01-DATA-002-H2 のチェック内容。"""

from helpers import TARGET, load

F = TARGET / "fixtures"


def setup(day):
    s, q = load("schema"), load("quality")
    st = {int(r["store_id"]) for r in s.read(F / "stores.csv")[1]}
    hist = q.to_num(s.read(F / "history.csv")[1])
    _, rows = s.read(F / "incoming" / f"{day}.csv")
    good, _ = s.split(rows, s.validate(rows, st))
    return q, q.to_num(good), hist, st


def test_1_届いたか():
    q, b, hist, st = setup("2026-12-03")
    assert q.completeness(b, st) == [5, 18, 26, 54, 71, 99, 113]
    q, b, hist, st = setup("2026-12-02")
    assert q.completeness(b, st) == [33] and q.partial_stores(b) == [48, 61, 90]


def test_2_値段と量():
    q, b, hist, st = setup("2026-12-03")
    up = q.unit_price_outliers(b, hist)
    assert len(up) == 8 and {s for s, _ in up} == {77}
    assert q.volume_outliers(b, hist) == [77]
    q, b, hist, st = setup("2026-12-01")
    assert q.unit_price_outliers(b, hist) == [] and q.volume_outliers(b, hist) == []


def test_3_関所():
    q, b, hist, st = setup("2026-12-01")
    assert q.run_checks(b, hist, st, "2026-12-01") == [] and q.gate([]) == "pass"
    q, b, hist, st = setup("2026-12-02")
    r = q.run_checks(b, hist, st, "2026-12-02")
    assert [n for n, _, _ in r] == ["completeness", "partial"] and q.gate(r) == "warn"
    q, b, hist, st = setup("2026-12-03")
    r = q.run_checks(b, hist, st, "2026-12-03")
    assert [(n, sev) for n, sev, _ in r] == [("completeness", "error"), ("unit_price", "error"), ("volume", "warn")]
    assert q.gate(r) == "stop"
    assert q.run_checks(b, hist, st, "2026-12-04")[0][0] == "freshness"


def test_4_予測への影響():
    q, b, hist, st = setup("2026-12-03")
    f0, f1 = q.forecast(hist), q.forecast(hist + b)
    assert len(f0) == 120 and f0[77] == 121087 and f0[1] == 102123
    assert f1[77] == 2023717, "単位を間違えた 1 日で、店舗 77 の予測が 16.7 倍になる"
    assert (sum(f0.values()), sum(f1.values())) == (10911373, 12724633)
