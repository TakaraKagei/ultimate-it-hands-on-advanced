"""A01-AIML-008-H1 のチェック内容。"""

import numpy as np

from helpers import load

CFG = dict(vocab=10, ctx=8, d=16, n_heads=2, n_layers=1)


def setup():
    tensor = load("tensor")      # 先に読む（gpt が同じ tensor を使うように）
    gpt = load("gpt")
    rng = np.random.default_rng(0)
    x = rng.integers(0, 10, (2, 8))
    return gpt, tensor, x, np.roll(x, -1, axis=1)


def test_1_パラメータ():
    gpt, tensor, _, _ = setup()
    P = gpt.init(CFG, seed=0)
    assert all(isinstance(p, tensor.Tensor) for p in P.values()), "init は、名前 → Tensor の辞書を返そう"
    assert P["tok"].shape == (10, 16) and P["pos"].shape == (8, 16) and P["W_out"].shape == (16, 10)
    total = sum(p.data.size for p in P.values())
    assert total == 3696, f"パラメータの数は 3696 のはずですが {total} でした（設計の表と見比べよう）"
    again = gpt.init(CFG, seed=0)
    assert np.array_equal(P["0.W_q"].data, again["0.W_q"].data), "同じ seed なら、同じ初期値になるはずです"


def test_2_前向きの形と注意の重み():
    gpt, _, x, _ = setup()
    P = gpt.init(CFG, seed=0)
    logits, weights = gpt.forward(P, CFG, x)
    assert logits.shape == (2, 8, 10), f"logits は (2, 8, 10) のはずです：{logits.shape}"
    assert len(weights) == 1 and weights[0].shape == (2, 2, 8, 8), "注意の重みは、層ごとに (B, ヘッド, T, T) のはずです"
    w = np.asarray(weights[0])
    assert np.allclose(w.sum(-1), 1) and np.allclose(np.triu(w, 1), 0), "重みは行ごとに合計1、未来は0のはずです"


def test_3_最初の損失():
    gpt, _, x, y = setup()
    P = gpt.init(CFG, seed=0)
    L = float(gpt.loss(P, CFG, x, y).data)
    assert abs(L - np.log(10)) < 0.1, f"最初の損失は、ほぼ log(10)＝2.30 のはずですが {L:.3f} でした（初期値が大きすぎない？）"


def test_4_未来を見ない():
    gpt, _, x, _ = setup()
    P = gpt.init(CFG, seed=0)
    a, _ = gpt.forward(P, CFG, x)
    x2 = x.copy()
    x2[:, 5:] = (x2[:, 5:] + 3) % 10
    b, _ = gpt.forward(P, CFG, x2)
    assert np.allclose(a.data[:, :5], b.data[:, :5]), "後ろのトークンを変えても、前の位置の logits は変わらないはずです"


def test_5_位置を使っている():
    gpt, _, _, _ = setup()
    P = gpt.init(CFG, seed=0)
    logits, _ = gpt.forward(P, CFG, np.full((1, 8), 3))
    assert not np.allclose(logits.data[0, 0], logits.data[0, 5]), \
        "同じトークンが並んでも、位置が違えば logits は違うはずです（位置の埋め込みを足した？）"


def test_6_勾配():
    gpt, _, x, y = setup()
    P = gpt.init(CFG, seed=1)
    L = gpt.loss(P, CFG, x, y)
    L.backward()
    for name in ["tok", "pos", "0.W_q", "0.W_k", "0.W_o", "0.W_1", "0.ln2.g", "W_out"]:
        p = P[name]
        for idx in list(np.ndindex(p.shape))[:3]:
            old = p.data[idx]
            p.data[idx] = old + 1e-5
            up = float(gpt.loss(P, CFG, x, y).data)
            p.data[idx] = old - 1e-5
            down = float(gpt.loss(P, CFG, x, y).data)
            p.data[idx] = old
            num = (up - down) / 2e-5
            assert abs(num - p.grad[idx]) <= 1e-6 + 1e-4 * abs(num), f"{name}{idx} の勾配が数値微分と合いません：{p.grad[idx]} と {num}"
