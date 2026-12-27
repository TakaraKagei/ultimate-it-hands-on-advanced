"""A01-COMP-003-H1 のチェック内容。"""

import asyncio
import math
import time

from helpers import load


def nap(x):
    time.sleep(0.05)
    return x * 10


def test_1_順番どおりに返す():
    p = load("pools")
    items = list(range(8))
    assert p.run_serial(nap, items[:3]) == [0, 10, 20]
    slow_first = lambda x: (time.sleep(0.01 * (8 - x)), x)[1]
    assert p.run_threads(slow_first, items, 8) == items, "終わった順ではなく、items の順"
    assert p.run_processes(math.factorial, [3, 4, 5], 2) == [6, 24, 120]


def test_2_待つ仕事はスレッドで速くなる():
    p = load("pools")
    items = list(range(20))
    ts, r1 = p.timed(p.run_serial, nap, items)
    tt, r2 = p.timed(p.run_threads, nap, items, 10)
    assert r1 == r2 and ts >= 0.95 and tt < 0.4, (ts, tt)


def test_3_asyncioで同時に動かす数を絞る():
    p = load("pools")
    now = {"n": 0, "max": 0}

    async def job(x):
        now["n"] += 1
        now["max"] = max(now["max"], now["n"])
        await asyncio.sleep(0.03)
        now["n"] -= 1
        return x * 2

    t, r = p.timed(p.run_async, job, list(range(12)), 3)
    assert r == [x * 2 for x in range(12)]
    assert now["max"] == 3, "同時に動くのは limit 個まで"
    assert 0.1 < t < 0.5


def test_4_アムダールの法則():
    p = load("pools")
    assert abs(p.amdahl(0.9, 8) - 1 / (0.1 + 0.9 / 8)) < 1e-9
    assert abs(p.amdahl(1.0, 8) - 8) < 1e-9 and abs(p.amdahl(0.0, 8) - 1) < 1e-9
    assert p.amdahl(0.5, 10**9) < 2.0001
    sec, r = p.timed(sum, [1, 2, 3])
    assert r == 6 and sec >= 0
