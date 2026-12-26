"""A01-DB-002-H2 のチェック内容。"""

from helpers import load


def mods():
    load("btree")
    return load("fill")


def test_1_詰まり具合():
    f = mods()
    o = f.orders(4000)
    assert o["sequential"][:3] == [0, 1, 2] and o["reverse"][:2] == [3999, 3998]
    assert sorted(o["random"]) == list(range(4000)) and o["random"] != o["sequential"]
    assert f.orders(50, seed=3)["random"] == f.orders(50, seed=3)["random"]
    seq = f.build(o["sequential"], 16)
    rnd = f.build(o["random"], 16)
    assert abs(f.utilization(seq) - 0.5) < 0.03, f.utilization(seq)
    assert 0.62 < f.utilization(rnd) < 0.78, f.utilization(rnd)
    seq.check()


def test_2_右に寄せて分ける():
    f = mods()
    t = f.RightHeavyTree(4)
    assert "BPlusTree" in [c.__name__ for c in type(t).__mro__], "btree.py の BPlusTree を受け継ぐ"
    for k in range(1, 11):
        t.insert(k, None)
    t.check()
    assert t.leaves() == [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10]], t.leaves()
    for k in [2.5, 2.6]:
        t.insert(k, None)
    assert t.leaves()[0] == [1, 2], "真ん中に入れてあふれたときは、ふつうに半分に分ける"
    o = f.orders(4000)
    assert f.utilization(f.build(o["sequential"], 16, f.RightHeavyTree)) > 0.97
    assert 0.62 < f.utilization(f.build(o["random"], 16, f.RightHeavyTree)) < 0.78


def test_3_覚えておける葉の数と読みこみ():
    f = mods()
    o = f.orders(20000)
    m_seq, t_seq = f.lru_misses(o["sequential"], 32, 20)
    m_rnd, t_rnd = f.lru_misses(o["random"], 32, 20)
    t_seq.check()
    assert m_seq == len(t_seq.leaves()), "連番では、新しい葉を1回ずつ読むだけ"
    assert m_rnd > 0.8 * 20000, m_rnd
    m_big, _ = f.lru_misses(o["random"], 32, 100000)
    _, t_all = f.lru_misses(o["random"], 32, 100000)
    assert m_big <= len(t_all.leaves()) + 1
