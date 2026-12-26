"""A01-AIML-001-H1 のチェック内容。"""

import sys

import numpy as np

from helpers import TARGET, load

sys.path.insert(0, str(TARGET))


def step_data(seed=0, n=400):
    rng = np.random.default_rng(seed)
    Xb = rng.integers(0, 10, (n, 3))
    y = np.where(Xb[:, 1] >= 6, 5.0, 1.0)
    return Xb, y


def leaves(nodes, Xb):
    """各行が、どの葉に着くか。"""
    out = []
    for row in Xb:
        k = 0
        while nodes[k][0] != -1:
            j, b, left, right, _ = nodes[k]
            k = left if row[j] <= b else right
        out.append(k)
    return np.array(out)


def test_1_いちばん良い区切りを見つける():
    t = load("tree")
    Xb, y = step_data()
    nodes = t.fit_tree(Xb, y, max_depth=1, min_leaf=5, n_bins=10)
    assert nodes[0][0] == 1 and nodes[0][1] == 5, f"列1を「5以下か」で分けるのが最も良いはず：{nodes[0][:2]}"
    assert np.allclose(t.predict_tree(nodes, Xb), y), "葉の値は、そこに着いた行の平均"
    assert len(nodes) == 3, "深さ1なら、根と2つの葉"


def test_2_深さと葉の大きさを守る():
    t = load("tree")
    rng = np.random.default_rng(1)
    Xb = rng.integers(0, 16, (300, 4))
    y = rng.normal(size=300) + Xb[:, 0] * 0.3
    for depth, ml in ((2, 10), (4, 30)):
        nodes = t.fit_tree(Xb, y, max_depth=depth, min_leaf=ml, n_bins=16)
        lv = leaves(nodes, Xb)
        sizes = np.bincount(lv)[np.unique(lv)]
        assert sizes.min() >= ml, f"葉の行数は min_leaf（{ml}）以上：{sizes.min()}"
        assert len(np.unique(lv)) <= 2 ** depth, "深さ d の木の葉は、2のd乗個まで"
        assert np.allclose(t.predict_tree(nodes, Xb), [y[lv == k].mean() for k in lv])


def test_3_ブースティング():
    t = load("tree")
    rng = np.random.default_rng(2)
    X = rng.uniform(-1, 1, (500, 3))
    y = 3 * (X[:, 0] > 0) * (X[:, 1] > 0) + X[:, 2] + rng.normal(0, 0.1, 500)
    m = t.GBDT(n_trees=60, lr=0.3, max_depth=2, min_leaf=5).fit(X, y)
    st = m.staged(X)
    assert st.shape == (61, 500), "staged は（木の数 ＋ 1, 行数）"
    assert np.allclose(st[0], y.mean()), "木が0本のときの予測は、y の平均"
    assert np.allclose(st[-1], m.predict(X)), "predict は、全部の木を使った予測"
    err = np.abs(st - y).mean(1)
    assert err[-1] < err[0] * 0.3, "学習用のデータでは、木を足すほど外れが小さくなるはず"
    one = t.GBDT(n_trees=60, lr=0.3, max_depth=1, min_leaf=5).fit(X, y)
    assert np.abs(m.predict(X) - y).mean() < np.abs(one.predict(X) - y).mean() - 0.1, \
        "深さ2なら、2つの列の組み合わせ（x0 と x1 が両方正）を表せるはず"


def test_4_一部の行で学ぶ():
    t = load("tree")
    rng = np.random.default_rng(3)
    X = rng.uniform(size=(300, 2))
    y = X[:, 0] * 4 + rng.normal(0, 0.2, 300)
    a = t.GBDT(20, 0.3, 2, 5, subsample=0.5, seed=1).fit(X, y).predict(X)
    b = t.GBDT(20, 0.3, 2, 5, subsample=0.5, seed=1).fit(X, y).predict(X)
    c = t.GBDT(20, 0.3, 2, 5, subsample=0.5, seed=2).fit(X, y).predict(X)
    assert np.allclose(a, b), "同じ seed なら、同じ結果"
    assert not np.allclose(a, c), "subsample ＜ 1 なら、seed で選ぶ行が変わるはず"
