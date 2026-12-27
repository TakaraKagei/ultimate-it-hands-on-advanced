"""A01-ARCH-002-H1 のチェック内容。"""

import random
import sys
import threading
import time

from helpers import TARGET, load


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def test_1_期限と古い値():
    c = load("cache")
    clk = Clock()
    cache = c.TTLCache(clock=clk, stale_sec=10)
    cache.set("k", "v", ttl=5)
    assert cache.get("k") == "v" and cache.get_stale("k") == ("v", True)
    clk.t = 106
    assert cache.get("k") is None and cache.get_stale("k") == ("v", False)
    clk.t = 116
    assert cache.get_stale("k") is None and cache.get("missing") is None
    cache.set("k", "v", ttl=5)
    cache.delete("k")
    assert cache.get("k") is None


def test_2_一回にまとめる():
    c = load("cache")
    sf = c.SingleFlight()
    calls = []
    go = threading.Event()

    def slow():
        calls.append(1)
        time.sleep(0.2)
        return 42
    got = []

    def user():
        go.wait()
        got.append(sf.do("k", slow))
    ts = [threading.Thread(target=user) for _ in range(30)]
    for t in ts:
        t.start()
    go.set()
    for t in ts:
        t.join()
    assert got == [42] * 30 and len(calls) == 1, f"読み込みが {len(calls)} 回"
    assert sf.do("k", lambda: 7) == 7, "終わったあとの呼び出しは、もう一度実行してください"


def test_3_失敗も全員に():
    c = load("cache")
    sf = c.SingleFlight()

    def boom():
        raise RuntimeError("DB が落ちた")
    try:
        sf.do("k", boom)
    except RuntimeError:
        pass
    else:
        raise AssertionError("例外は呼んだ人に返してください")
    assert sf.do("k", lambda: 1) == 1


def test_4_期限をずらす():
    c = load("cache")
    rnd = random.Random(1)
    v = [c.jittered_ttl(300, 0.1, rnd) for _ in range(2000)]
    assert 270 <= min(v) and max(v) <= 330 and len(set(v)) > 1900
    assert c.jittered_ttl(300, 0, rnd) == 300


def test_5_人気のキーで_DBは一回():
    c = load("cache")
    sys.path.insert(0, str(TARGET / "tools"))
    from fakedb import FakeDB
    for stale in (False, True):
        db = FakeDB()
        cache = c.TTLCache(stale_sec=60)
        sf = c.SingleFlight()
        if stale:
            cache.set("m", "old", ttl=0.0001)
            time.sleep(0.01)
        go = threading.Event()
        got = []

        def user():
            go.wait()
            got.append(c.read_through(cache, "m", db.load, ttl=60, sf=sf, stale_ok=stale))
        ts = [threading.Thread(target=user) for _ in range(100)]
        for t in ts:
            t.start()
        go.set()
        for t in ts:
            t.join()
        time.sleep(0.2)
        assert db.queries == 1, f"stale_ok={stale} で DB に {db.queries} 回"
        assert cache.get("m") == "m の中身"
        if stale:
            assert set(got) == {"old"}, "古い値があれば、待たずにそれを返してください"
