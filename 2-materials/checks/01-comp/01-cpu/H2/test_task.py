"""A01-COMP-001-H2 のチェック内容。"""

import numpy as np

from helpers import load


def test_1_2ビットのカウンタ():
    p = load("predictor")
    c = p.TwoBit()
    assert c.predict() is True, "はじめは state ＝ 2（弱く「分岐する」）"
    c.update(False)
    assert c.predict() is False, "1回外れると、state 1 で「分岐しない」になる"
    for _ in range(5):
        c.update(True)
    assert c.state == 3, "state は3より大きくならない"
    c.update(False)
    assert c.predict() is True, "強く「分岐する」（3）なら、1回外れても予測は変わらない"
    for _ in range(5):
        c.update(False)
    assert c.state == 0, "state は0より小さくならない"


def test_2_外れた割合():
    p = load("predictor")
    assert p.miss_rate(p.TwoBit(), [True] * 100) == 0
    alt = [True, False] * 200
    assert abs(p.miss_rate(p.TwoBit(), alt) - 0.5) < 0.02, "交互の型は、2ビットのカウンタでは半分外れる"
    assert p.miss_rate(p.History(1), alt, warmup=10) == 0, "直前の1回を覚えれば、交互の型は当てられる"
    seq = [False] + [True] * 9                     # 1回目と2回目が外れる
    assert abs(p.miss_rate(p.TwoBit(), seq) - 2 / 10) < 1e-9
    assert abs(p.miss_rate(p.TwoBit(), seq, warmup=1) - 1 / 9) < 1e-9, "warmup 回目より前は数えない（割る数も減らす）"


def test_3_履歴の長さ():
    p = load("predictor")
    o = p.pattern(64, 20000, np.random.default_rng(3))
    assert len(o) == 20000 and np.array_equal(o[:64], o[64:128]), "長さ64の型を、くり返す"
    assert 0.3 < np.mean(o) < 0.7
    long_ = p.miss_rate(p.History(12), o, warmup=10000)
    short = p.miss_rate(p.History(2), o, warmup=10000)
    rnd = p.miss_rate(p.History(12), np.random.default_rng(4).random(20000) < 0.5, warmup=10000)
    assert long_ < 0.05, f"12回分を覚えれば、長さ64の型はほとんど当てられるはず：{long_:.2f}"
    assert short > 0.25, f"2回分では、長さ64の型は当てられないはず：{short:.2f}"
    assert 0.4 < rnd < 0.6, "本当にランダムなら、どう覚えても半分外れる"
