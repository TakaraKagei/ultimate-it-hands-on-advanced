"""A01-DB-006-H2 のチェック内容。"""

from helpers import load


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_1_分ける():
    b = load("backfill")
    assert b.ranges(1, 10, 4) == [(1, 5), (5, 9), (9, 11)]
    assert b.ranges(1, 8, 4) == [(1, 5), (5, 9)]
    assert b.ranges(5, 5, 100) == [(5, 6)]
    assert b.ranges(10, 9, 3) == []
    try:
        b.ranges(1, 10, 0)
        raise AssertionError("size が 1 より小さいと ValueError")
    except ValueError:
        pass


def test_2_大きさの調整():
    b = load("backfill")
    assert b.next_size(1000, 0.1, 0.2) == 2000
    assert b.next_size(1000, 1.0, 0.2) == 500, "一度に半分まで"
    assert b.next_size(1000, 0.25, 0.2) == 800
    assert b.next_size(1000, 0.0, 0.2) == 2000
    assert b.next_size(150, 1.0, 0.2) == 100, "low より小さくしない"
    assert b.next_size(90_000, 0.01, 0.2) == 100_000, "high より大きくしない"


def test_3_残りの時間():
    b = load("backfill")
    assert b.eta(100, 1000, 2.0) == 18.0
    assert b.eta(1000, 1000, 5.0) == 0.0
    try:
        b.eta(0, 10, 1.0)
        raise AssertionError("1行も終わっていなければ ValueError")
    except ValueError:
        pass


def test_4_順に流す():
    b = load("backfill")
    clock, calls, slept = Clock(), [], []

    def execute(lo, hi):
        calls.append((lo, hi))
        clock.t += 0.01 * (hi - lo)
        return hi - lo - 1

    rep = b.run(execute, 1, 25, 10, pause=0.5, sleep=lambda s: (slept.append(s), setattr(clock, "t", clock.t + s)),
                clock=clock)
    assert calls == [(1, 11), (11, 21), (21, 26)]
    assert (rep.batches, rep.rows, rep.sizes) == (3, 22, [10, 10, 5])
    assert abs(rep.slowest - 0.1) < 1e-9
    assert slept == [0.5, 0.5], "最後のあとは休まない"
    assert abs(rep.seconds - (0.25 + 1.0)) < 1e-9, "seconds は休んだ時間も含めた全体"


def test_5_大きさを合わせながら():
    b = load("backfill")
    clock, seen = Clock(), []

    def execute(lo, hi):
        clock.t += 0.001 * (hi - lo)       # 1行 1ミリ秒
        return hi - lo

    rep = b.run(execute, 1, 5000, 100, target=0.4, clock=clock, on_batch=lambda lo, hi, n, s: seen.append((lo, n)))
    assert rep.sizes[:4] == [100, 200, 400, 400], rep.sizes
    assert rep.rows == 5000 and seen[0] == (1, 100)
