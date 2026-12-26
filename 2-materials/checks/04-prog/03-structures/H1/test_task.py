"""A01-PROG-003-H1 のチェック内容。"""

import random

from helpers import load


def test_1_入れて取り出す():
    M = load("hashtable")
    h = M.HashTable()
    assert h.capacity == 8 and len(h) == 0
    h["a"] = 1
    h["b"] = 2
    h["a"] = 10
    assert h["a"] == 10 and h["b"] == 2 and len(h) == 2
    assert "a" in h and "z" not in h
    try:
        h["z"]
    except KeyError:
        pass
    else:
        raise AssertionError("ないキーは KeyError")
    for bad in (0, 6, 12):
        try:
            M.HashTable(size=bad)
        except ValueError:
            pass
        else:
            raise AssertionError("size は2のべき乗だけ")


def test_2_広げる():
    M = load("hashtable")
    h = M.HashTable()
    ref = {}
    for i in range(1000):
        h[f"k{i}"] = i
        ref[f"k{i}"] = i
        assert len(h) * 3 <= h.capacity * 2, "入っている数は、場所の数の 2/3 まで"
    assert h.capacity & (h.capacity - 1) == 0
    assert all(h[k] == v for k, v in ref.items())
    assert sorted(h.keys()) == sorted(ref)


def test_3_墓石():
    M = load("hashtable")
    h = M.HashTable(lambda k: 0)           # 全部ぶつかる
    for k in "abc":
        h[k] = k.upper()
    del h["b"]
    assert h["c"] == "C", "消したところで探すのをやめない"
    assert "b" not in h and len(h) == 2
    try:
        del h["b"]
    except KeyError:
        pass
    else:
        raise AssertionError("ないキーを消すと KeyError")
    h["d"] = "D"
    assert h["d"] == "D" and sorted(h.keys()) == ["a", "c", "d"]


def test_4_ばらばらに():
    M = load("hashtable")
    rng = random.Random(4)
    h, ref = M.HashTable(), {}
    for _ in range(5000):
        k = rng.randrange(300)
        op = rng.random()
        if op < 0.5:
            h[k] = op
            ref[k] = op
        elif op < 0.8 and k in ref:
            del h[k]
            del ref[k]
        else:
            assert (k in h) == (k in ref)
    assert len(h) == len(ref) and sorted(h.keys()) == sorted(ref)
    assert all(h[k] == v for k, v in ref.items())


def test_5_ぶつかりを数える():
    M = load("hashtable")
    assert M.bad_hash("AB") == 65 + 66
    codes = [f"M{i:05d}" for i in range(2000)]
    probes = {}
    for fn in (hash, M.bad_hash):
        h = M.HashTable(fn)
        for c in codes:
            h[c] = 1
        h.probes = 0
        for c in codes:
            assert h[c] == 1
        probes[fn.__name__] = h.probes / len(codes)
    assert probes["hash"] < 3, probes
    assert probes["bad_hash"] > 50 * probes["hash"], f"悪いハッシュでは、のぞく場所がずっと多い {probes}"
