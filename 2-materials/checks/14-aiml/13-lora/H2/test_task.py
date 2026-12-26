"""A01-AIML-013-H2 のチェック内容。"""

import numpy as np

from helpers import TARGET, load


def small():
    import sys
    sys.path.insert(0, str(TARGET))
    import lm
    rng = np.random.default_rng(0)
    model = lm.LM(50, ctx=4, dim=8, hidden=16)
    X = rng.integers(0, 50, (300, 4))
    y = (X[:, -1] + 1) % 50
    return lm, model, X, y


def test_1_LoRAを付ける():
    lora = load("lora")
    m = load("finetune")
    lm, model, X, y = small()
    new = m.add_lora(model, 2)
    assert new is not model and isinstance(model.layers[1], lm.Linear), "元のモデルは変えずに、新しいモデルを返そう"
    kinds = [type(layer).__name__ for layer in new.layers]
    assert kinds.count("LoRALinear") == 3, f"3つの Linear を、全部 LoRALinear に取りかえよう：{kinds}"
    assert new.n_trainable() == 2 * (32 + 16) + 2 * (16 + 16) + 2 * (16 + 50), "学習するのは、A と B だけ（埋め込みも固定）"
    assert np.allclose(new.forward(X[:10]), model.forward(X[:10]))
    assert isinstance(new.layers[1], lora.LoRALinear)


def test_2_学習しても元の重みは変わらない():
    m = load("finetune")
    lm, model, X, y = small()
    W0 = [layer.W.copy() for layer in model.layers if hasattr(layer, "W")]
    new = m.add_lora(model, 2)
    lm.train(new, X, y, 200, np.random.default_rng(1), lr=1e-2)
    bases = [new.layers[0].W] + [layer.base.W for layer in new.layers if hasattr(layer, "base")]
    assert all(np.allclose(a, b) for a, b in zip(W0, bases)), "LoRA で学習しても、元の重みは変わらないはず"
    assert all(np.allclose(a, b) for a, b in zip(W0, [layer.W for layer in model.layers if hasattr(layer, "W")]))


def test_3_合体():
    m = load("finetune")
    lm, model, X, y = small()
    new = m.add_lora(model, 2, alpha=6)
    lm.train(new, X, y, 200, np.random.default_rng(1), lr=1e-2)
    merged = m.merge_lora(new)
    assert all(type(layer).__name__ != "LoRALinear" for layer in merged.layers), "merge_lora のあとは、LoRALinear が残らない"
    assert np.allclose(merged.forward(X[:50]), new.forward(X[:50])), "合体しても、同じ出力になるはず"


def test_4_学習しながら測る():
    m = load("finetune")
    lm, model, X, y = small()
    before = lm.evaluate(model, X, y)
    h = m.finetune(model, (X, y), {"train": (X, y)}, 300, np.random.default_rng(1), lr=1e-2, every=100)
    assert [r["step"] for r in h] == [0, 100, 200, 300], "step 0（学習の前）から、every 回ごとに記録しよう"
    assert np.isclose(h[0]["train"], before) and h[-1]["train"] < before - 0.5, "学習すると、損失は下がるはず"
