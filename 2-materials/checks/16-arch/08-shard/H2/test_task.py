"""A01-ARCH-008-H2 のチェック内容。"""

from helpers import load

N4 = ["db1", "db2", "db3", "db4"]


def test_1_範囲で分ける():
    s = load("shard")
    rs = s.RangeShards([100, 200, 300], N4)
    assert [rs.node_for(k) for k in (0, 99, 100, 250, 300, 10**9)] == ["db1", "db1", "db2", "db3", "db4", "db4"]


def test_2_範囲で探す():
    s = load("shard")
    rs = s.RangeShards([100, 200, 300], N4)
    assert rs.nodes_for_range(120, 180) == ["db2"]
    assert rs.nodes_for_range(50, 250) == ["db1", "db2", "db3"]
    assert s.HashShards(N4).nodes_for_range(120, 180) == N4, "ハッシュでは全部に聞く"


def test_3_増える番号は最後の台へ():
    s = load("shard")
    rs = s.RangeShards([250_001, 500_001, 750_001], N4)
    load_r = s.write_load(rs, range(1_000_001, 1_002_001))
    assert load_r == {"db1": 0, "db2": 0, "db3": 0, "db4": 2000}, "書きこみの来ない台も 0 で入れる"
    load_h = s.write_load(s.HashShards(N4), range(1_000_001, 1_002_001))
    assert sum(load_h.values()) == 2000 and min(load_h.values()) > 400


def test_4_人気のキーを散らす():
    s = load("shard")
    assert [s.salted("hot", i, 4) for i in range(6)] == ["hot#0", "hot#1", "hot#2", "hot#3", "hot#0", "hot#1"]
    assert s.salted_reads("hot", 3) == ["hot#0", "hot#1", "hot#2"]


def test_5_散らすと偏りが減る():
    s, r = load("shard"), load("ring")
    ring = r.Ring(N4 + ["db5"], 100)
    writes = ["hot" if i % 3 == 0 else f"k{i % 500}" for i in range(30_000)]
    imb = []
    for n in (1, 16):
        keys = [s.salted(k, i, n) if k == "hot" else k for i, k in enumerate(writes)]
        imb.append(r.imbalance(r.counts(ring, keys)))
    assert imb[0] > 1.6 and imb[1] < imb[0] - 0.4, imb
