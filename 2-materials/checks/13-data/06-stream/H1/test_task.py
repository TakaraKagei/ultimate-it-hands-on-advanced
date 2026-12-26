"""A01-DATA-006-H1 のチェック内容。"""

from helpers import TARGET, load

JSONL = TARGET / "fixtures" / "orders_stream.jsonl"


def test_1_窓に分ける():
    w = load("windows")
    assert w.tumbling(0, 60) == 0 and w.tumbling(59.9, 60) == 0 and w.tumbling(60, 60) == 60
    assert w.hopping(130, 300, 60) == [0, 60, 120]
    assert w.hopping(400, 300, 60) == [120, 180, 240, 300, 360]
    assert w.hopping(10, 300, 60) == [0]


def test_2_セッション():
    w = load("windows")
    assert w.sessions([1, 2, 10, 40, 41, 100], 15) == [(1, 10), (40, 41), (100, 100)]
    assert w.sessions([5, 3, 4], 1) == [(3, 5)], "並べてから切る"
    assert w.sessions([], 10) == []


def test_3_重複を除く():
    w = load("windows")
    ev = w.load(JSONL)
    assert len(ev) == 5565
    u = w.dedup(ev)
    assert len(u) == 5462 and u[0]["event_id"] == ev[0]["event_id"]
    a = [{"event_id": "x", "arrival_time": 1}, {"event_id": "y", "arrival_time": 2}, {"event_id": "x", "arrival_time": 3}]
    assert [e["arrival_time"] for e in w.dedup(a)] == [1, 2]


def test_4_全部そろってから数える():
    w = load("windows")
    ev = w.load(JSONL)
    t = w.batch_totals(ev, 60)
    assert len(t) == 60 and sum(c for c, _ in t.values()) == 5462 and sum(s for _, s in t.values()) == 5890830
    assert t[1200] == (111, t[1200][1]) and t[2100][0] == 102
    p = w.batch_totals(ev, 60, "arrival_time")
    assert p[2100][0] == 137, "届いた時刻で数えると、店 17 のまとめ送りが 12:35 に入る"
    assert [c for c, _ in w.batch_totals(ev, 300).values()][:4] == [373, 310, 304, 490]
