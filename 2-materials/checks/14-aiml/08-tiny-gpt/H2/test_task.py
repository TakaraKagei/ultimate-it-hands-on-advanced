"""A01-AIML-008-H2 のチェック内容。"""

import numpy as np

from helpers import load

CFG = dict(vocab=4, ctx=8, d=16, n_heads=2, n_layers=1)
PATTERN = np.array([0, 1, 2, 3] * 60)


def test_1_切り出し():
    m = load("train")
    x, y = m.get_batch(np.arange(100), 8, 5, np.random.default_rng(0))
    assert x.shape == (5, 8) and y.shape == (5, 8)
    assert np.array_equal(y, x + 1), "y は、x を1つ右へずらしたもの（次のトークン）のはずです"
    assert x.min() >= 0 and y.max() <= 99, "data の外を切り出していないか"


def test_2_Adam():
    m = load("train")
    tensor = load("tensor")
    p = tensor.Tensor([1.0, -2.0])
    opt = m.Adam({"p": p}, lr=0.1)
    p.grad[...] = [0.5, -3.0]
    opt.step()
    assert np.allclose(p.data, [0.9, -1.9], atol=1e-6), f"Adam の最初の1歩は、どの値も lr だけ動くはずです：{p.data}"
    opt.zero_grad()
    assert np.all(p.grad == 0), "zero_grad で、勾配を0に戻そう"


def test_3_学習():
    m = load("train")
    P, history = m.train(PATTERN, CFG, steps=150, batch=16, lr=1e-2, seed=0, eval_data=PATTERN, eval_every=50)
    assert [h["step"] for h in history] == [50, 100, 150], "記録は eval_every 回ごとのはずです"
    assert "eval" in history[-1], "eval_data を渡したら、記録に eval を入れよう"
    assert history[-1]["train"] < 0.05, f"くり返しのデータなら、損失は0近くまで下がるはずです：{history[-1]['train']:.3f}"


def test_4_文を作る():
    m = load("train")
    P, _ = m.train(PATTERN, CFG, steps=150, batch=16, lr=1e-2, seed=0)
    out = m.generate(P, CFG, [0, 1, 2, 3, 0, 1, 2, 3, 0, 1], 12, np.random.default_rng(0))
    assert len(out) == 22, "ids と、作った n トークンを合わせて返そう"
    assert out[10:] == [2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1], f"学んだくり返しが続くはずです：{out[10:]}"
    again = m.generate(P, CFG, [0, 1], 5, np.random.default_rng(1))
    assert again == m.generate(P, CFG, [0, 1], 5, np.random.default_rng(1)), "同じ乱数なら、同じ結果になるはずです"
