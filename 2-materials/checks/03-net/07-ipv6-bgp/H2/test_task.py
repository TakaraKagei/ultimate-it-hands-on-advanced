"""A01-NET-007-H2 のチェック内容。"""

from helpers import load

P = "2001:db8:4b00::/48"


def small(G):
    """  1 ===peer=== 2
         |            |
         3            4      （1→3、2→4 はお客さん）
          \\          /
              5               （5 は 3 と 4 のお客さん）"""
    n = G.Net()
    n.link(1, 2, "peer")
    n.link(1, 3, "customer")
    n.link(2, 4, "customer")
    n.link(3, 5, "customer")
    n.link(4, 5, "customer")
    return n


def test_1_つなぐ():
    G = load("bgpsim")
    n = G.Net()
    n.link(1, 2, "customer")
    assert n.rel[1][2] == "customer" and n.rel[2][1] == "provider"
    for bad in ((1, 1, "peer"), (1, 3, "friend")):
        try:
            n.link(*bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad} は ValueError")


def test_2_経路が広がる():
    G = load("bgpsim")
    n = small(G)
    n.announce(5, P)
    rounds = n.run()
    assert rounds == 3, "5 → 3・4 → 1・2 と、3ラウンドで落ち着く"
    assert n.best(5, P) == {"path": [5], "from": None}
    assert n.best(1, P) == {"path": [1, 3, 5], "from": 3}
    assert n.best(2, P)["path"] == [2, 4, 5]


def test_3_選び方():
    G = load("bgpsim")
    n = small(G)
    n.link(1, 4, "peer")                         # 1 から 4 へ、ピアの近道
    n.announce(5, P)
    n.run()
    assert n.best(1, P)["path"] == [1, 3, 5], "道の長さが同じなら、お客さんから来た経路（3）をピア（4）より選ぶ"
    m = G.Net()
    m.link(10, 20, "provider")
    m.link(10, 30, "provider")
    m.link(20, 99, "customer")
    m.link(30, 40, "customer")
    m.link(40, 99, "customer")
    m.announce(99, P)
    m.run()
    assert m.best(10, P)["path"] == [10, 20, 99], "好みが同じなら、短い道"
    k = G.Net()
    k.link(7, 3, "provider")
    k.link(7, 2, "provider")
    k.link(3, 9, "customer")
    k.link(2, 9, "customer")
    k.announce(9, P)
    k.run()
    assert k.best(7, P)["from"] == 2, "好みも長さも同じなら、番号の小さい隣"


def test_4_伝えてよい経路():
    G = load("bgpsim")
    n = G.Net()
    n.link(100, 1, "customer")                  # 1 は 100 と 200 のお客さん（2本の回線）
    n.link(200, 1, "customer")
    n.announce(100, "2001:db8:100::/40")
    n.run()
    assert n.best(1, "2001:db8:100::/40")["path"] == [1, 100]
    assert n.best(200, "2001:db8:100::/40") is None, "上流（100）からの経路を、別の上流（200）に伝えない"
    n.export_all.add(1)
    n.run()
    assert n.best(200, "2001:db8:100::/40")["path"] == [200, 1, 100], "export_all なら伝えてしまう（経路の漏れ）"


def test_5_ぐるぐる回らない():
    G = load("bgpsim")
    n = G.Net()
    n.link(1, 2, "peer")
    n.link(2, 3, "peer")
    n.link(3, 1, "peer")
    for a in (1, 2, 3):
        n.export_all.add(a)
    n.announce(1, P)
    n.run()
    for a in (2, 3):
        assert 1 in n.best(a, P)["path"] and len(set(n.best(a, P)["path"])) == len(n.best(a, P)["path"])
    assert n.best(1, P) == {"path": [1], "from": None}


def test_6_線が切れる():
    G = load("bgpsim")
    n = small(G)
    n.announce(5, P)
    n.run()
    n.unlink(3, 5)
    n.run()
    assert n.best(3, P)["path"] == [3, 1, 2, 4, 5]
    assert n.best(1, P)["path"] == [1, 2, 4, 5]


def test_7_いちばん長く一致():
    G = load("bgpsim")
    n = small(G)
    n.announce(5, P)
    n.announce(4, "2001:db8:4b00:8000::/49")
    n.run()
    pre, r = n.lookup(1, "2001:db8:4b00:8000::1")
    assert pre == "2001:db8:4b00:8000::/49" and r["path"][-1] == 4
    pre, r = n.lookup(1, "2001:db8:4b00:1::1")
    assert pre == P and r["path"][-1] == 5
    assert n.lookup(1, "2001:db8:9999::1") is None
