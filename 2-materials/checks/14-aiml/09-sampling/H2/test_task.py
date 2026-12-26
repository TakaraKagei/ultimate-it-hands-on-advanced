"""A01-AIML-009-H2 のチェック内容。小さな「にせのモデル」（直前のトークンだけで次を決める表）を使う。"""

import numpy as np

from helpers import load

# 直前のトークン → 次のトークンの logits（語彙は4）
TABLE = np.log(np.array([
    [0.1, 0.7, 0.1, 0.1],
    [0.1, 0.1, 0.6, 0.2],
    [0.5, 0.1, 0.1, 0.3],
    [0.25, 0.25, 0.25, 0.25],
]))


def fake(ids):
    return TABLE[ids[-1]]


def test_1_文を作る():
    m = load("measure")
    out = m.generate(fake, [0], 6, np.random.default_rng(0), temperature=0)
    assert out == [0, 1, 2, 0, 1, 2, 0], f"温度0なら、いちばん確率の高い道をたどるはずです：{out}"
    a = m.generate(fake, [3], 10, np.random.default_rng(5))
    assert len(a) == 11 and a == m.generate(fake, [3], 10, np.random.default_rng(5)), "同じ乱数なら、同じ結果になるはずです"


def test_2_多様さ():
    m = load("measure")
    assert np.isclose(m.distinct_n([[1, 2, 1, 2]], 2), 2 / 3), "(1,2)(2,1)(1,2) の3つのうち、種類は2つ"
    assert np.isclose(m.distinct_n([[1, 2], [1, 2], [2, 3]], 2), 2 / 3), "列をまたいで数えよう"
    assert m.distinct_n([[1]], 2) == 0.0, "n-gram がなければ0"


def test_3_くり返し():
    m = load("measure")
    assert np.isclose(m.repeat_rate([1, 2, 3, 1, 2, 3], 3), 1 / 4), "(1,2,3)(2,3,1)(3,1,2)(1,2,3) のうち、前に出たのは1つ"
    assert m.repeat_rate([5, 6, 7, 8], 2) == 0.0


def test_4_らしさ():
    m = load("measure")
    got = m.avg_logprob(fake, [0, 1, 2, 3], 1)
    want = (np.log(0.7) + np.log(0.6) + np.log(0.3)) / 3
    assert np.isclose(got, want), f"ids[1:] の各トークンの log 確率の平均は {want:.4f} のはずです：{got}"
