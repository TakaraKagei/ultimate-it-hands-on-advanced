"""A01-ARCH-003-H2 のチェック内容。"""

import random

from helpers import load


def test_1_バックオフ():
    r = load("retry")
    assert [r.backoff(a, 0.1, 10) for a in range(4)] == [0.1, 0.2, 0.4, 0.8]
    assert r.backoff(20, 0.1, 10) == 10


def test_2_ジッタ():
    r = load("retry")
    rnd = random.Random(1)
    v = [r.full_jitter(3, 0.1, 10, rnd) for _ in range(5000)]
    assert 0 <= min(v) and max(v) <= 0.8 and 0.35 < sum(v) / len(v) < 0.45


def test_3_すぐ再試行():
    r = load("retry")
    out = r.simulate(1000, 10, "immediate", seed=1603)
    assert out["left"] == 0 and out["calls"] == 50500 and max(out["per_tick"]) == 1000


def test_4_ジッタは呼び出しが少ない():
    r = load("retry")
    imm = r.simulate(1000, 10, "immediate", seed=1603)
    bo = r.simulate(1000, 10, "backoff", seed=1603)
    fj = r.simulate(1000, 10, "full_jitter", seed=1603)
    assert bo["left"] > 0, "ジッタのないバックオフは、全員が同じ時刻に戻ってきて終わらない"
    assert fj["left"] == 0 and fj["calls"] < imm["calls"] / 5
    assert fj["done_at"] < 30


def test_5_知らないやり方():
    r = load("retry")
    try:
        r.simulate(20, 10, "magic")
    except ValueError:
        return
    raise AssertionError("知らない strategy は ValueError にしてください")
