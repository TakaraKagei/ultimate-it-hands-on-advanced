"""A01-AIML-007-H1 のチェック内容。"""

import numpy as np

from helpers import load


def test_1_softmax():
    m = load("attention")
    x = np.array([[1.0, 2.0, 3.0], [1000.0, 1000.0, 1000.0]])
    s = m.softmax(x)
    assert np.allclose(s.sum(axis=-1), 1), "行ごとの合計は1のはずです"
    assert np.allclose(s[1], 1 / 3), "大きな数でも、あふれずに計算しよう（最大値を引いてから exp）"
    assert np.allclose(s[0], np.exp([1, 2, 3]) / np.exp([1, 2, 3]).sum())
    s = m.softmax(np.array([0.0, -np.inf, 1.0]))
    assert s[1] == 0 and np.isclose(s.sum(), 1), "-inf の重みは0になるはずです"


def test_2_因果マスク():
    m = load("attention")
    got = m.causal_mask(3)
    want = np.array([[True, False, False], [True, True, False], [True, True, True]])
    assert got.dtype == bool and np.array_equal(got, want), f"causal_mask(3) は下三角の True のはずです：\n{got}"


def test_3_スケール付き内積注意():
    m = load("attention")
    rng = np.random.default_rng(0)
    Q, K, V = rng.normal(size=(4, 8)), rng.normal(size=(6, 8)), rng.normal(size=(6, 3))
    out, w = m.attention(Q, K, V)
    s = Q @ K.T / np.sqrt(8)
    want_w = np.exp(s - s.max(1, keepdims=True))
    want_w /= want_w.sum(1, keepdims=True)
    assert w.shape == (4, 6) and out.shape == (4, 3), f"重みは (4, 6)、出力は (4, 3) のはずです：{w.shape}, {out.shape}"
    assert np.allclose(w, want_w), "重みは softmax(Q K^T ÷ √d) のはずです（√d で割った？ 行ごとの softmax？）"
    assert np.allclose(out, want_w @ V)


def test_4_マスクすると未来を見ない():
    m = load("attention")
    rng = np.random.default_rng(1)
    X = rng.normal(size=(5, 4))
    out, w = m.attention(X, X, X, m.causal_mask(5))
    assert np.allclose(np.triu(w, 1), 0), "マスクした（未来の）位置の重みは0のはずです"
    assert np.allclose(w.sum(axis=1), 1), "マスクしても、行ごとの合計は1のはずです（softmax の前にマスクする）"
    assert np.allclose(out[0], X[0]), "最初の位置は、自分しか見られないので、出力は自分の V のはずです"
    X2 = X.copy()
    X2[3:] += 100
    out2, _ = m.attention(X2, X2, X2, m.causal_mask(5))
    assert np.allclose(out[:3], out2[:3]), "後ろの位置を変えても、前の位置の出力は変わらないはずです"


def test_5_マルチヘッド():
    m = load("attention")
    rng = np.random.default_rng(2)
    X = rng.normal(size=(5, 8))
    P = {k: rng.normal(size=(8, 8)) / 3 for k in ["W_q", "W_k", "W_v", "W_o"]}
    out, w = m.multi_head(X, P, n_heads=2)
    assert out.shape == (5, 8) and w.shape == (2, 5, 5), f"出力は (5, 8)、重みは (2, 5, 5) のはずです：{out.shape}, {w.shape}"
    Q, K, V = X @ P["W_q"], X @ P["W_k"], X @ P["W_v"]
    heads = []
    for h in range(2):
        s = slice(h * 4, (h + 1) * 4)
        o, _ = m.attention(Q[:, s], K[:, s], V[:, s], m.causal_mask(5))
        heads.append(o)
    assert np.allclose(out, np.concatenate(heads, 1) @ P["W_o"]), "ヘッドごとに列を分けて注意し、つなげてから W_o をかけよう"
    out_nc, w_nc = m.multi_head(X, P, n_heads=2, causal=False)
    assert not np.allclose(np.triu(w_nc[0], 1), 0), "causal=False なら、未来の位置も見るはずです"
