"""A01-ARCH-007-H1 のチェック内容。"""

from helpers import load


def test_1_最初はburstまで通る():
    r = load("ratelimit")
    b = r.TokenBucket(rate=10, burst=5, now=0.0)
    assert [b.allow(0.0) for _ in range(6)] == [True] * 5 + [False]


def test_2_時間でたまる():
    r = load("ratelimit")
    b = r.TokenBucket(rate=10, burst=5, now=0.0)
    for _ in range(5):
        b.allow(0.0)
    assert b.allow(0.05) is False, "0.05 秒では 0.5 個しかたまらない"
    assert b.allow(0.1) is True
    assert b.allow(100.0) and sum(b.allow(100.0) for _ in range(10)) == 4, "たまるのは burst まで"


def test_3_待つ時間とcost():
    r = load("ratelimit")
    b = r.TokenBucket(rate=2, burst=4, now=0.0)
    assert b.retry_after(0.0) == 0.0
    assert b.allow(0.0, cost=3) and b.allow(0.0, cost=3) is False
    assert abs(b.retry_after(0.0, cost=3) - 1.0) < 1e-9, "残り 1 個。3 個には 2 個足りない＝1 秒"


def test_4_固定ウィンドウ():
    r = load("ratelimit")
    f = r.FixedWindow(limit=3, window=10)
    assert [f.allow(t) for t in (0, 1, 2, 3)] == [True, True, True, False]
    assert f.allow(10.0) is True, "次の区切りで数え直す"
    f = r.FixedWindow(limit=100, window=60)
    times = [59.0 + i * 0.01 for i in range(201)]
    ok = [t for t in times if f.allow(t)]
    assert len(ok) == 200, "区切りの前後で 2 倍通ってしまう（固定ウィンドウの弱点）"


def test_5_どの区間でも():
    r = load("ratelimit")
    assert r.max_in_any([0, 1, 2, 10, 10.5], 5) == 3
    assert r.max_in_any([0, 5, 10], 5) == 1, "区間の長さちょうど離れていれば、同じ区間に入らない"
    b = r.TokenBucket(100 / 60, 100)
    ok = [t for t in [59.0 + i * 0.01 for i in range(201)] if b.allow(t)]
    assert r.max_in_any(ok, 60) <= 104
