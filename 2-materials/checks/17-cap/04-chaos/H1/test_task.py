"""A01-CAP-004-H1 のチェック内容。"""

import sys

from helpers import TARGET

sys.path.insert(0, str(TARGET))


def _m():
    import app.resilience as m
    return m


def test_1_待つ時間():
    m = _m()
    one = lambda: 1.0  # noqa: E731
    assert [m.backoff(i, 0.1, 2.0, one) for i in range(6)] == [0.1, 0.2, 0.4, 0.8, 1.6, 2.0], "上限まで倍にしていく"
    assert m.backoff(3, 0.1, 2.0, lambda: 0.0) == 0.0
    assert m.backoff(3, 0.1, 2.0, lambda: 0.5) == 0.4, "full jitter：0 〜 上限の一様乱数（乱数 × 上限）"


def test_2_送り直してよい失敗だけ送り直す():
    m = _m()
    calls, slept = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise TimeoutError()
        return "ok"
    assert m.retry(flaky, attempts=3, base=0.1, cap=2.0, sleep=slept.append, rng=lambda: 1.0) == "ok"
    assert len(calls) == 3 and slept == [0.1, 0.2]

    class Declined(Exception):
        pass
    n = []

    def declined():
        n.append(1)
        raise Declined()
    try:
        m.retry(declined, attempts=5, sleep=lambda s: None)
        assert False, "例外が出ていない"
    except Declined:
        pass
    assert len(n) == 1, "決済を断られた（業務の失敗）は、送り直さない"


def test_3_あきらめる():
    m = _m()
    n, slept = [], []

    def down():
        n.append(1)
        raise ConnectionError()
    try:
        m.retry(down, attempts=3, sleep=slept.append, rng=lambda: 1.0)
        assert False, "例外が出ていない"
    except ConnectionError:
        pass
    assert len(n) == 3 and len(slept) == 2, "最後の失敗のあとは待たない"


def test_4_ブレーカーが開く():
    m = _m()
    t = [0.0]
    b = m.CircuitBreaker(threshold=3, cooldown=1.0, clock=lambda: t[0])
    assert b.state == "closed" and b.allow()
    b.failure()
    b.failure()
    b.success()
    b.failure()
    b.failure()
    assert b.state == "closed", "成功したら、続けての失敗の数は 0 に戻る"
    b.failure()
    assert b.state == "open" and not b.allow()
    t[0] = 0.9
    assert not b.allow()
    try:
        b.call(lambda: "x")
        assert False, "開いているのに呼んだ"
    except m.CircuitOpen:
        pass


def test_5_半開きで1件だけ試す():
    m = _m()
    t = [0.0]
    b = m.CircuitBreaker(threshold=1, cooldown=1.0, clock=lambda: t[0])
    b.failure()
    t[0] = 1.0
    assert b.state == "half_open"
    assert b.allow() and not b.allow(), "半開きで試すのは 1 件だけ"
    b.failure()
    assert b.state == "open", "試しが失敗したら、また開く"
    t[0] = 1.5
    assert not b.allow()
    t[0] = 2.0
    assert b.allow()
    b.success()
    assert b.state == "closed" and b.allow() and b.allow()
    assert b.call(lambda: 42) == 42
