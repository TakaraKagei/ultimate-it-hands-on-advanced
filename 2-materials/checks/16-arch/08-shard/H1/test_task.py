"""A01-ARCH-008-H1 のチェック内容。"""

import hashlib

from helpers import load

KEYS = [f"user-{i}" for i in range(20_000)]
N4 = ["db1", "db2", "db3", "db4"]


def test_1_決まったハッシュ():
    r = load("ring")
    want = int.from_bytes(hashlib.md5(b"user-1").digest()[:8], "big")
    assert r.h("user-1") == want, "md5 の先頭 8 バイトを大きい順（big）で数にする"
    assert r.ModHash(N4).node_for("user-1") == N4[want % 4]


def test_2_余りだと多く動く():
    r = load("ring")
    m = r.moved(r.ModHash(N4), r.ModHash(N4 + ["db5"]), KEYS)
    assert 0.75 < m < 0.85


def test_3_輪の上で時計回り():
    r = load("ring")
    ring = r.Ring(["a", "b", "c"], vnodes=1)
    pts = sorted((r.h(f"{n}#0"), n) for n in "abc")
    for k in KEYS[:300]:
        x = r.h(k)
        want = next((n for p, n in pts if p > x), pts[0][1])
        assert ring.node_for(k) == want, f"{k} は時計回りで最初の点の台へ"


def test_4_足しても少しだけ動く():
    r = load("ring")
    a, b = r.Ring(N4, 100), r.Ring(N4 + ["db5"], 100)
    assert 0.15 < r.moved(a, b, KEYS) < 0.25
    for k in KEYS[:2000]:
        if a.node_for(k) != b.node_for(k):
            assert b.node_for(k) == "db5", "動くのは新しい台へだけ"
    a.remove("db4")
    assert all(a.node_for(k) != "db4" for k in KEYS[:500])


def test_5_仮想ノードでそろう():
    r = load("ring")
    i1 = r.imbalance(r.counts(r.Ring(N4 + ["db5"], 1), KEYS))
    i100 = r.imbalance(r.counts(r.Ring(N4 + ["db5"], 100), KEYS))
    assert i100 < 1.15 and i1 > i100
    assert r.imbalance({"a": 10, "b": 30}) == 1.5
