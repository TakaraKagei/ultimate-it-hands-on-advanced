"""A01-CLOUD-001-H2 のチェック内容。fixtures/chaos_plans.json は、実験で使った落ちる予定。"""

import json

from helpers import TARGET, load


def plans():
    d = json.loads((TARGET / "fixtures" / "chaos_plans.json").read_text(encoding="utf-8"))
    return d["T"], d["plans"]["s1"], d["plans"]["s2"]


def test_1_予定():
    s = load("simulate")
    T, p1, p2 = plans()
    assert s.schedule(1, T, 4.0, 2.0) == [tuple(x) for x in p1], "実験と同じ予定を作れる"
    assert s.schedule(2, T, 4.0, 2.0) == [tuple(x) for x in p2]


def test_2_区間():
    s = load("simulate")
    assert s.merge([(5, 7), (1, 3), (2, 4)]) == [(1, 4), (5, 7)]
    assert s.intersect([(0, 4), (6, 9)], [(3, 7)]) == [(3, 4), (6, 7)]
    assert s.length([(0, 2), (1, 3), (5, 6)]) == 4


def test_3_予想():
    s = load("simulate")
    T, p1, p2 = plans()
    assert s.predict([p1], T, "one") == 0.65
    assert s.predict([p1, p2], T, "pick") == 0.725, "やり直さないと、台ごとの平均にしかならない"
    assert s.predict([p1, p2], T, "any") == 0.9222
    assert s.predict([p1, p1], T, "any") == 0.65, "同じ予定で落ちる2台（同じゾーン）は、1台と同じ"


def test_4_長く回す():
    s = load("simulate")
    a = s.long_run(3, 4.0, 2.0)
    assert abs(a - 2 / 3) < 0.01, "MTBF/(MTBF+MTTR) に近づく"
