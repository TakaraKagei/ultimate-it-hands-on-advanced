"""A01-ARCH-005-H1 のチェック内容。"""

from helpers import load


def test_1_ランポート時計():
    c = load("clocks")
    a, b = c.Lamport(), c.Lamport()
    assert a.tick() == 1 and a.send() == 2
    assert b.recv(2) == 3, "受け取ったら max(自分, 相手) + 1"
    b.tick()
    b.tick()
    ts = b.send()
    assert ts == 6 and a.recv(ts) == 7
    assert a.recv(1) == 8


def test_2_ベクトル時計():
    c = load("clocks")
    a, b = c.VectorClock("A", "AB"), c.VectorClock("B", "AB")
    m = a.send()
    assert m == {"A": 1, "B": 0}
    assert b.recv(m) == {"A": 1, "B": 1}
    m["A"] = 99
    assert b.v["A"] == 1, "渡したベクトルを、あとから書きかえられても影響しない（コピーを返す）"


def test_3_比べる():
    c = load("clocks")
    assert c.compare({"A": 1, "B": 0}, {"A": 1, "B": 1}) == "before"
    assert c.compare({"A": 2, "B": 1}, {"A": 1, "B": 1}) == "after"
    assert c.compare({"A": 1, "B": 0}, {"A": 0, "B": 1}) == "concurrent"
    assert c.compare({"A": 1}, {"A": 1, "B": 0}) == "equal"


def test_4_同時を見分ける():
    c = load("clocks")
    a, b = c.VectorClock("A", "AB"), c.VectorClock("B", "AB")
    x = a.send()
    y = b.send()
    assert c.compare(x, y) == "concurrent"
    b.recv(x)
    z = b.send()
    assert c.compare(x, z) == "before"


def test_5_最後に書いたほう():
    c = load("clocks")
    assert c.lww((5, "A", "x"), (3, "B", "y"))[2] == "x"
    assert c.lww((5, "A", "x"), (5, "B", "y"))[2] == "y", "時刻が同じなら店の名前で決める"
