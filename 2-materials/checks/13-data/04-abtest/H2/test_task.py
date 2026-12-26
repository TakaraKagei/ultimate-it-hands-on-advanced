"""A01-DATA-004-H2 のチェック内容。"""

from helpers import TARGET, load

CSV = TARGET / "fixtures" / "ab_sessions.csv"


def test_1_のぞき見():
    p = load("pitfalls")
    r = p.peeking_false_positive(n_sims=300, seed=1)
    assert r == {"end": 0.06333333333333334, "peek": 0.23333333333333334}
    assert r["peek"] > 3 * r["end"]


def test_2_たくさんの組():
    t, p = load("abtest"), load("pitfalls")
    seg = p.segment_tests(t.load(CSV))
    assert len(seg) == 42 and seg[0][0] == ("android", "new", "中国四国")
    hits = [(g, round(d, 3)) for g, d, pv in seg if pv < 0.05]
    assert hits == [(("ios", "returning", "中部"), 0.041), (("web", "new", "関東"), 0.047)]
    assert sum(p.holm([pv for _, _, pv in seg])) == 0


def test_3_Holm():
    p = load("pitfalls")
    assert p.holm([0.01, 0.04, 0.03, 0.005]) == [True, False, False, True]
    assert p.holm([0.001, 0.002, 0.003]) == [True, True, True]
    assert p.holm([0.2, 0.01]) == [False, True]


def test_4_目新しさ():
    t, p = load("abtest"), load("pitfalls")
    rows = t.load(CSV)
    lift = p.daily_lift(rows)
    assert len(lift) == 14 and round(lift[2][1], 4) == 0.0461
    r = p.lift_after(rows, 4)
    assert round(r["diff"], 4) == 0.0057 and 0.08 < r["p"] < 0.09, "目新しさを除くと、有意とは言えない"
