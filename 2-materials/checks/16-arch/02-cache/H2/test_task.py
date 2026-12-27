"""A01-ARCH-002-H2 のチェック内容。"""

from helpers import load


def test_1_混ぜ方():
    w = load("writes")
    got = w.interleavings(["a", "b"], ["x"])
    assert sorted(map(tuple, got)) == [("a", "b", "x"), ("a", "x", "b"), ("x", "a", "b")]
    assert len(w.interleavings(list("RRR"), list("WW"))) == 10


def test_2_一つの並び():
    w = load("writes")
    assert w.run(["R1", "R2", "R3"], "set") == {"db": "v1", "cache": "v1"}
    assert w.run(["R1", "R2", "R3", "W1", "W2"], "delete") == {"db": "v2", "cache": None}
    assert w.run(["R1", "R2", "R3", "W1", "W2"], "set") == {"db": "v2", "cache": "v2"}
    assert w.run(["R1", "R2", "W1", "W2", "R3"], "delete") == {"db": "v2", "cache": "v1"}
    assert w.run(["R1", "R2", "W1", "W2", "R3"], "versioned") == {"db": "v2", "cache": "v2"}


def test_3_読む人と書く人():
    w = load("writes")
    bad = [["R1", "R2", "W1", "W2", "R3"]]
    assert w.stale_cases("set") == bad and w.stale_cases("delete") == bad
    assert w.stale_cases("versioned") == []


def test_4_書く人二人():
    w = load("writes")
    a, b = ("W1", "W2"), ("X1", "X2")
    assert len(w.stale_cases("set", a, b)) == 2
    assert w.stale_cases("delete", a, b) == [] and w.stale_cases("versioned", a, b) == []


def test_5_失われる書きこみ():
    w = load("writes")
    times = [29.0, 29.6, 29.95, 30.0, 30.2]
    assert w.lost_on_failover(times, 0.5, 30.0) == [29.6, 29.95, 30.0]
    assert w.lost_on_failover(times, 0.0, 30.0) == []
