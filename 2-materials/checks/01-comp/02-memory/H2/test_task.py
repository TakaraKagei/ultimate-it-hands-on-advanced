"""A01-COMP-002-H2 のチェック内容。"""

import numpy as np

from helpers import load


def test_1_ひと回りの輪():
    t = load("traces")
    for n in (2, 3, 10, 257):
        nxt = t.sattolo(n, np.random.default_rng(n))
        assert sorted(nxt) == list(range(n)), "0〜n−1 の並べ替えにしよう"
        seen, i = set(), 0
        for _ in range(n):
            seen.add(i)
            i = nxt[i]
        assert i == 0 and len(seen) == n, "0 からたどると、全部を1回ずつ通って 0 に戻る輪にしよう"
    a = t.chase(1024, 128, np.random.default_rng(0), rounds=2)
    assert len(a) == 16 and a[0] == 0 and a[:8] == a[8:], "8区画を2周。住所は 区画の番号 × slot"
    assert sorted(a[:8]) == [k * 128 for k in range(8)]


def test_2_順に読む・表を読む():
    t = load("traces")
    assert t.sequential(32, 8, rounds=2) == [0, 8, 16, 24, 0, 8, 16, 24]
    assert t.matrix(2, 8, "row") == [0, 8, 16, 24]
    assert t.matrix(2, 8, "col") == [0, 16, 8, 24], "列の順：下のマスへ進む"


def test_3_階層の時間():
    t = load("traces")
    c = load("cache")
    seq = t.sequential(4096, 8, rounds=2)
    L1 = c.Cache(8192, 64, 4)
    avg = t.hierarchy_time([(L1, 1.0)], 100.0, seq, warmup=512)
    assert abs(avg - 1.0) < 1e-9, "2周目は全部 L1 にある"
    L1, L2 = c.Cache(1024, 64, 2), c.Cache(16384, 64, 4)
    big = t.sequential(4096, 64, rounds=2)
    avg = t.hierarchy_time([(L1, 1.0), (L2, 5.0)], 100.0, big, warmup=64)
    assert abs(avg - 5.0) < 1e-9, "L1 に入りきらず L2 に入る範囲なら、2周目は L2 の時間"
    L1, L2 = c.Cache(1024, 64, 2), c.Cache(16384, 64, 4)
    avg = t.hierarchy_time([(L1, 1.0), (L2, 5.0)], 100.0, big)
    assert abs(avg - (64 * 100 + 64 * 5) / 128) < 1e-9, "1周目はメモリ。ミスした段にも入れる（L2 にも入る）"
