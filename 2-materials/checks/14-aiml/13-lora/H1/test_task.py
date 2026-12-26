"""A01-AIML-013-H1 のチェック内容。"""

import numpy as np

from helpers import TARGET, load


def setup():
    import sys
    sys.path.insert(0, str(TARGET))
    import lm
    rng = np.random.default_rng(0)
    base = lm.Linear(6, 5, rng)
    base.b[:] = rng.normal(size=5)
    return lm, base, rng.normal(size=(4, 6))


def test_1_はじめは元と同じ():
    m = load("lora")
    lm, base, x = setup()
    layer = m.LoRALinear(base, r=2)
    assert layer.A.shape == (6, 2) and layer.B.shape == (2, 5), "A は（入力 × r）、B は（r × 出力）"
    assert np.allclose(layer.forward(x), base.forward(x)), "B を0から始めれば、学習の前は元の層と同じ出力になる"
    assert len(layer.params) == 2 and layer.params[0] is layer.A and layer.params[1] is layer.B, "学習するのは A と B だけ"
    assert layer.trainable is True and np.isclose(layer.scale, 1.0), "alpha を渡さないときは alpha ＝ r（scale ＝ 1）"
    assert np.isclose(m.LoRALinear(base, r=4, alpha=8).scale, 2.0), "scale ＝ alpha ÷ r"


def test_2_勾配():
    m = load("lora")
    lm, base, x = setup()
    layer = m.LoRALinear(base, r=2, alpha=6)
    layer.B[:] = np.random.default_rng(1).normal(size=layer.B.shape)
    g = np.random.default_rng(2).normal(size=(4, 5))
    layer.forward(x)
    gx = layer.backward(g)

    def f():
        return float((layer.forward(x) * g).sum())

    for name, P, G in (("A", layer.A, layer.grads[0]), ("B", layer.B, layer.grads[1])):
        e, i = 1e-6, (1, 1)
        P[i] += e; a = f(); P[i] -= 2 * e; b = f(); P[i] += e
        assert np.isclose(G[i], (a - b) / (2 * e), rtol=1e-4), f"{name} の勾配が、数値で求めた勾配と合いません"
    x2 = x.copy(); x2[0, 0] += 1e-6
    num = float((layer.forward(x2) * g).sum() - (layer.forward(x) * g).sum()) / 1e-6
    assert np.isclose(gx[0, 0], num, rtol=1e-3), "入力への勾配（backward の戻り値）には、差分の道の分も入れよう"
    assert np.allclose(base.W, setup()[1].W), "元の重み W は変えない"


def test_3_合体():
    m = load("lora")
    lm, base, x = setup()
    W0 = base.W.copy()
    layer = m.LoRALinear(base, r=3, alpha=12)
    layer.B[:] = np.random.default_rng(3).normal(size=layer.B.shape)
    merged = layer.merge()
    assert isinstance(merged, lm.Linear), "merge は、ふつうの Linear を返そう"
    assert np.allclose(merged.forward(x), layer.forward(x)), "merge したあとも、同じ出力になるはず（scale を忘れていない？）"
    assert np.allclose(base.W, W0), "merge しても、元の base の重みは変えない"
