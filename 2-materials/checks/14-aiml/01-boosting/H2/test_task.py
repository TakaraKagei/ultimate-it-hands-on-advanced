"""A01-AIML-001-H2 のチェック内容。"""

import sys

import numpy as np

from helpers import TARGET, load

sys.path.insert(0, str(TARGET))


def test_1_シャッフルして分ける():
    s = load("search")
    sp = s.kfold(103, 5, np.random.default_rng(0))
    assert len(sp) == 5
    vals = np.concatenate([va for _, va in sp])
    assert sorted(vals.tolist()) == list(range(103)), "検証の行を全部合わせると、どの行もちょうど1回"
    for tr, va in sp:
        assert len(set(tr) & set(va)) == 0 and len(tr) + len(va) == 103, "学習と検証は重ならない"
    assert not np.array_equal(np.sort(sp[0][1]), np.arange(len(sp[0][1]))), "行をシャッフルしてから分けよう"


def test_2_時間の順に分ける():
    s = load("search")
    sp = s.time_splits(100, 3, 20)
    assert len(sp) == 3
    assert [len(va) for _, va in sp] == [20, 20, 20] and sp[-1][1][-1] == 99, "最後の検証は、最後の行で終わる"
    for i, (tr, va) in enumerate(sp):
        assert tr.max() < va.min(), "学習の行は、全部、検証より前（未来で学習しない）"
        assert np.array_equal(tr, np.arange(len(tr))) and np.array_equal(va, np.arange(va[0], va[0] + 20))
        assert va[0] == len(tr), "学習のすぐあとから検証する"
    assert len(sp[0][0]) < len(sp[1][0]) < len(sp[2][0]), "学習の範囲は、だんだん広がる"


def test_3_設定の作り方():
    s = load("search")
    g = s.grid({"lr": [0.1, 0.3], "max_depth": [1, 2, 3]})
    assert len(g) == 6 and {"lr": 0.3, "max_depth": 2} in g
    cf = s.random_configs({"lr": (0.01, 0.5), "n_trees": (10, 500), "max_depth": [2, 4]}, 200, np.random.default_rng(0))
    assert len(cf) == 200
    lr = np.array([c["lr"] for c in cf])
    assert all(isinstance(c["n_trees"], int) and 10 <= c["n_trees"] <= 500 for c in cf), "両方が整数の範囲なら、整数にする"
    assert lr.min() >= 0.01 and lr.max() <= 0.5 and isinstance(cf[0]["lr"], float)
    assert 0.3 < np.mean(lr < 0.07) < 0.7, "対数で一様に選ぶと、0.01〜0.07 と 0.07〜0.5 が、だいたい半分ずつになる"
    assert {c["max_depth"] for c in cf} == {2, 4}


def test_4_探して入れ子で測る():
    s = load("search")
    rng = np.random.default_rng(4)
    X = rng.uniform(size=(240, 3))
    y = 10 * (X[:, 0] > 0.5) + rng.normal(0, 1, 240)
    cf = [{"n_trees": 1, "lr": 0.01, "max_depth": 1}, {"n_trees": 30, "lr": 0.3, "max_depth": 2}, {"n_trees": 5, "lr": 0.1, "max_depth": 1}]
    sp = s.time_splits(240, 3, 40)
    best, score, scores = s.search(cf, X, y, sp)
    assert len(scores) == 3 and best == cf[1] and np.isclose(score, min(scores))
    assert np.isclose(scores[1], s.cv_mae(cf[1], X, y, sp))
    asked = []

    def inner(m):
        asked.append(m)
        return s.time_splits(m, 2, 20)

    maes, chosen = s.nested_cv(cf, X, y, sp, inner)
    assert asked == [120, 160, 200], "内側の分け方は、外側の学習の行だけから作る（inner に学習の行数を渡す）"
    assert len(maes) == 3 and all(c == cf[1] for c in chosen)
    assert all(m < 3 for m in maes), "選んだ設定で、外側の学習の行すべてで学習し、外側の検証で測ろう"
