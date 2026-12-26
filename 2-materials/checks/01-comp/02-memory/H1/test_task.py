"""A01-COMP-002-H1 のチェック内容。"""

from helpers import load


def test_1_ラインとセット():
    c = load("cache").Cache(1024, line=64, ways=2)      # 8セット
    assert c.n_sets == 8, "セットの数は size ÷ (line × ways)"
    assert c.access(0) is False, "はじめはミス"
    assert c.access(63) is True, "同じライン（0〜63）はヒット"
    assert c.access(64) is False, "次のラインはミス"
    assert (c.hits, c.misses) == (1, 2)


def test_2_LRUで追い出す():
    m = load("cache")
    c = m.Cache(1024, line=64, ways=2)
    a, b, d = 0, 512, 1024            # どれもセット0
    c.access(a); c.access(b)
    c.access(a)                        # a を最近使ったことにする
    c.access(d)                        # あふれる → いちばん古い b を追い出す
    assert c.access(a) is True, "最近使った a は残る"
    assert c.access(b) is False, "いちばん長く使っていない b が追い出される"
    try:
        m.Cache(1000, line=64, ways=2)
    except ValueError:
        pass
    else:
        raise AssertionError("割り切れない大きさは ValueError にしよう")


def test_3_ミスの割合():
    m = load("cache")
    seq = list(range(0, 4096, 8))      # 4KB を 8 バイトずつ
    assert abs(m.miss_rate(m.Cache(8192, 64, 4), seq) - 1 / 8) < 1e-9, "1ラインに8個。最初の1個だけミス"
    big = list(range(0, 16384, 64)) * 2      # 16KB を2周
    assert m.miss_rate(m.Cache(8192, 64, 4), big, warmup=256) == 1.0, "入りきらない範囲を順に回ると、LRUでは毎回ミス"
    assert m.miss_rate(m.Cache(32768, 64, 4), big, warmup=256) == 0.0, "入りきるなら、2周目は全部ヒット"
    direct = [0, 8192] * 50
    assert m.miss_rate(m.Cache(8192, 64, 1), direct) == 1.0, "ways＝1で同じセットを取り合うと、毎回ミス"
    assert m.miss_rate(m.Cache(8192, 64, 2), direct, warmup=2) == 0.0, "ways＝2なら、両方入る"
