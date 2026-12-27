"""A01-ARCH-007-H2 のチェック内容。"""

import random

import pytest
from helpers import load


def _arrivals(seed=7):
    rnd = random.Random(seed)
    arr, normal = [], [f"app-{i:02d}" for i in range(20)]
    for c in normal:
        t = rnd.uniform(0, 1)
        while t < 20:
            arr.append((t, c))
            t += rnd.expovariate(1.0)
    t = 5.0
    while t < 12:
        arr.append((t, "bad"))
        t += rnd.expovariate(120)
    return arr, normal


def test_1_余裕があれば全部通る():
    s = load("shed")
    arr = [(i * 0.25, "a") for i in range(50)]          # 1 秒に 4 件
    for mode in ("unbounded", "bounded", "per_client"):
        r = s.simulate(mode, arr, capacity=100)
        assert s.summarize(r, ["a"])["ok"] == 50, mode
        assert r["wasted"] == 0


def test_2_ならべるだけだと無駄が出る():
    s = load("shed")
    arr = [(0.0, "a")] * 300                                # 1 件 1/64 秒。1 秒で 64 件
    r = s.simulate("unbounded", arr, capacity=64, deadline=1.0)
    t = s.summarize(r, ["a"])
    assert t["ok"] == 64 and t["timeout"] == 236 and r["wasted"] == 236
    with pytest.raises(ValueError):
        s.simulate("lifo", arr, capacity=100)


def test_3_待ちの上限で断る():
    s = load("shed")
    arr = [(0.0, "a")] * 300
    r = s.simulate("bounded", arr, capacity=64, queue_limit=50, deadline=1.0)
    t = s.summarize(r, ["a"])
    assert t["rejected"] == 249 and t["ok"] == 51 and r["wasted"] == 0, "処理中の 1 件と、待っている 50 件だけ受ける"


def test_4_クライアントごとの上限():
    s = load("shed")
    arr = [(i * 0.001, "bad") for i in range(1000)]          # 1 秒に 1,000 件
    r = s.simulate("per_client", arr, capacity=1000, client_rate=5, client_burst=10)
    assert s.summarize(r, ["bad"])["ok"] in (14, 15), "最初の 10 個と、1 秒で 5 個ぶん"


def test_5_こわれたアプリ1台():
    s = load("shed")
    arr, normal = _arrivals()
    rate = {}
    for mode in ("unbounded", "bounded", "per_client"):
        t = s.summarize(s.simulate(mode, arr, capacity=50, queue_limit=25, client_rate=5, client_burst=10), normal)
        rate[mode] = t["ok"] / t["sent"]
    assert rate["per_client"] > 0.99
    assert rate["unbounded"] < rate["bounded"] < rate["per_client"], rate
