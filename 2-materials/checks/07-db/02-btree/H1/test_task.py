"""A01-DB-002-H1 のチェック内容。"""

import random

from helpers import load


def make(keys, m=4):
    b = load("btree")
    t = b.BPlusTree(m)
    for k in keys:
        t.insert(k, f"v{k}")
    return t


def test_1_入れて探す():
    t = make([5, 1, 9, 3, 7, 2, 8, 4, 6, 10, 11, 12])
    t.check()
    assert t.get(7) == "v7" and t.get(100) is None and t.get(0) is None
    t.insert(7, "seven")
    assert t.get(7) == "seven" and len(t) == 12, "同じ鍵は値を上書きする（数は増えない）"
    assert t.leaves() == [[1, 2, 3, 4], [5, 6], [7, 8], [9, 10, 11, 12]], t.leaves()
    assert t.height() == 2 and t.splits == 3
    assert t.root.keys == [5, 7, 9]


def test_2_分けかた():
    t = make([1, 2, 3, 4, 5])
    assert t.leaves() == [[1, 2], [3, 4, 5]], "5個であふれた葉は、左に 5 // 2 = 2 個"
    assert t.root.keys == [3], "右の葉の最初の鍵を、親に写す"
    t = make(range(1, 15))
    t.check()
    assert t.height() == 3, "内側の節もあふれたら分け、真ん中の鍵を上に動かす"
    assert t.root.keys == [7] and [n.keys for n in t.root.children] == [[3, 5], [9, 11]]


def test_3_たくさん入れても決まりを守る():
    rng = random.Random(1)
    keys = rng.sample(range(100000), 5000)
    for m in (3, 4, 7, 64):
        t = make(keys, m)
        t.check()
        assert len(t) == 5000
        assert all(t.get(k) == f"v{k}" for k in keys[:300])
    b = load("btree")
    try:
        b.BPlusTree(2)
        raise AssertionError("max_keys が 3 より小さいときは ValueError")
    except ValueError:
        pass


def test_4_読んだ節の数と範囲():
    t = make(range(0, 1000, 2), 8)
    t.reads = 0
    assert t.get(500) == "v500"
    assert t.reads == t.height(), "1回の検索で読むのは、根から葉までの段の数"
    t.reads = 0
    got = t.range(100, 140)
    assert [k for k, _ in got] == list(range(100, 140, 2)) and got[0] == (100, "v100")
    leaves = [ks for ks in t.leaves() if any(100 <= k < 140 for k in ks)]
    assert t.reads <= t.height() + len(leaves) + 1, "範囲は、葉の右どなりをたどる（毎回根から探さない）"
    assert t.range(999, 2000) == [] and t.range(-5, 3) == [(0, "v0"), (2, "v2")]
    assert t.find_leaf(500).leaf and 500 in t.find_leaf(500).keys


def test_5_split_pointを使う():
    b = load("btree")

    class Spy(b.BPlusTree):
        calls = []

        def split_point(self, n, at_end):
            self.calls.append((n, at_end))
            return super().split_point(n, at_end)

    t = Spy(4)
    for k in [1, 2, 3, 4, 5]:
        t.insert(k, None)
    for k in [0, 0.5, 0.7]:
        t.insert(k, None)
    assert Spy.calls == [(5, True), (5, False)], Spy.calls
