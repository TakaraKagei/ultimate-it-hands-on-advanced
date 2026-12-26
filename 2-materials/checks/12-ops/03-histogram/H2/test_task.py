"""A01-OPS-003-H2 のチェック内容。"""

import json

from helpers import TARGET, load

FIX = TARGET / "fixtures"


def lat():
    return [json.loads(x) for x in (FIX / "latency.jsonl").read_text(encoding="utf-8").splitlines()]


def test_1_バケツの番号():
    e = load("exphist")
    assert e.base(0) == 2 and abs(e.base(1) - 2 ** 0.5) < 1e-12
    assert e.index(1, 0) == -1 and e.index(2, 0) == 0 and e.index(3, 0) == 1 and e.index(1, 3) == -1
    assert e.index(0.3, 4) == -28 and e.index(2, 3) == 7 and e.index(8, -1) == 1
    for sc in (0, 2, 5):
        for v in (0.0123, 0.3, 1.5, 7.77, 1000.0):
            lo, hi = e.bounds(e.index(v, sc), sc)
            assert lo < v <= hi * (1 + 1e-12), "値は (下の端, 上の端] に入る"


def test_2_下げても誤差は増えない():
    e = load("exphist")
    v = [x["ms"] / 1000 for x in lat()]
    big = e.ExpHist(max_size=10 ** 6, max_scale=5)
    small = e.ExpHist(max_size=10 ** 6, max_scale=3)
    for x in v:
        big.record(x)
        small.record(x)
    big.downscale(2)
    assert big.scale == 3 and big.counts == small.counts, "scale を下げると、はじめから低い scale で作ったのと同じ"


def test_3_入りきらなければ下げる():
    e = load("exphist")
    v = [x["ms"] / 1000 for x in lat()]
    got = {}
    for ms in (160, 40, 20):
        h = e.ExpHist(max_size=ms)
        for x in v:
            h.record(x)
        got[ms] = (h.scale, h.buckets(), round(h.quantile(0.99) * 1000, 1))
    assert got == {160: (4, 104, 122.4), 40: (2, 27, 115.1), 20: (1, 14, 106.7)}
    assert round(e.max_relative_error(4) * 100, 2) == 2.17 and round(e.max_relative_error(1) * 100, 2) == 17.16


def test_4_足し合わせる():
    e = load("exphist")
    rows = lat()
    hs = {k: e.ExpHist() for k in "abc"}
    for r in rows:
        hs[r["instance"]].record(r["ms"] / 1000)
    assert {k: h.scale for k, h in hs.items()} == {"a": 5, "b": 5, "c": 4}
    m = e.ExpHist()
    for k in "abc":
        m.merge(hs[k])
    assert m.count == 6000 and m.scale == 4 and round(m.quantile(0.99) * 1000, 1) == 122.4
