"""A01-COMP-003-H2 のチェック内容。"""

import functools
import random
import time

from helpers import load


def test_1_鍵で守る():
    s = load("shared")
    assert s.count_locked(4, 50_000) == 200_000
    assert s.count_local(4, 50_000) == 200_000
    u = s.count_unsafe(4, 50_000)
    assert isinstance(u, int) and 0 < u <= 200_000


def test_2_お金を移しても合計は変わらない():
    s = load("shared")
    rng = random.Random(3)
    plan = [(a, b, rng.randrange(1, 50)) for a, b in (rng.sample(range(5), 2) for _ in range(3000))]
    accts = [s.Account(i, 1000) for i in range(5)]
    assert s.run_transfers(accts, plan, 8) is True, "10 秒以内に終わる（デッドロックしない）"
    expect = [1000] * 5
    for a, b, m in plan:
        expect[a] -= m
        expect[b] += m
    assert [x.balance for x in accts] == expect and sum(expect) == 5000


def test_3_逆向きの移動を同時に():
    s = load("shared")
    accts = [s.Account(0, 10_000), s.Account(1, 10_000)]
    plan = [(0, 1, 1), (1, 0, 1)] * 5000
    assert s.run_transfers(accts, plan, 2) is True, "鍵をとる順をそろえると、デッドロックしない"
    assert accts[0].balance == accts[1].balance == 10_000


def test_4_遅い店は待ちすぎない():
    s = load("shared")
    st = load("tools.stores")
    t = time.perf_counter()
    ok, failed = s.fetch_all(functools.partial(st.afetch, slow=True), st.STORES, timeout=0.5, limit=20)
    took = time.perf_counter() - t
    assert failed == [17] and len(ok) == 39 and ok[1]["store"] == 1
    assert took < 1.5, took
