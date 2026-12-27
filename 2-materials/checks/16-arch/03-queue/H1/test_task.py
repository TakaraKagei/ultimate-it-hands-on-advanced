"""A01-ARCH-003-H1 のチェック内容。"""

from helpers import load


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_1_見えない時間():
    m = load("mq")
    clk = Clock()
    q = m.Queue(clock=clk, visibility=5)
    q.send("a")
    got = q.receive(1)
    assert [g["body"] for g in got] == ["a"] and got[0]["receives"] == 1
    assert q.receive(1) == [], "見えない間は渡さない"
    clk.t = 5
    again = q.receive(1)
    assert again and again[0]["receives"] == 2, "消さなければ、見えない時間のあとにもう一度渡す"
    assert q.delete(got[0]["receipt"]) is False, "古い receipt では消えない"
    assert q.delete(again[0]["receipt"]) is True and len(q) == 0


def test_2_FIFOのグループ():
    m = load("mq")
    clk = Clock()
    q = m.Queue(clock=clk, visibility=5, fifo=True)
    for g, b in (("A", "a1"), ("A", "a2"), ("B", "b1"), ("A", "a3")):
        q.send(b, group=g)
    got = q.receive(10)
    assert [g["body"] for g in got] == ["a1", "b1"], "同じグループは 1 つずつ、送った順に"
    q.delete(got[0]["receipt"])
    assert [g["body"] for g in q.receive(10)] == ["a2"]


def test_3_重複を捨てる():
    m = load("mq")
    clk = Clock()
    q = m.Queue(clock=clk, fifo=True, dedup_sec=300)
    assert q.send("x", group="g", dedup_id="e1") is not None
    assert q.send("x", group="g", dedup_id="e1") is None and len(q) == 1
    clk.t = 301
    assert q.send("x", group="g", dedup_id="e1") is not None and len(q) == 2


def test_4_DLQ():
    m = load("mq")
    clk = Clock()
    q = m.Queue(clock=clk, visibility=1, max_receives=3)
    q.send("bad")
    q.send("ok")
    for _ in range(3):
        got = q.receive(1)
        assert got[0]["body"] == "bad"
        clk.t += 1
    got = q.receive(1)
    assert got[0]["body"] == "ok", "3 回受け取られたものは DLQ へ移し、次を渡す"
    assert [d["body"] for d in q.dlq] == ["bad"]


def test_5_二度処理しない():
    m = load("mq")
    d = m.Idempotent()
    box = []
    assert d.handle("e1", lambda: box.append(1)) is True
    assert d.handle("e1", lambda: box.append(1)) is False
    assert box == [1]
