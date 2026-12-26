"""学習ずみのモデルを、お店の文章に合わせる（A01-AIML-013-H2 の模範解答）。"""

import copy

import lm
from lora import LoRALinear


def add_lora(model, r, alpha=None, seed=0):
    """全部の部品を固定し、Linear を LoRALinear に取りかえた、新しいモデルを返す（元のモデルは変えない）。"""
    new = copy.deepcopy(model)
    for k, layer in enumerate(new.layers):
        layer.trainable = False
        if isinstance(layer, lm.Linear):
            new.layers[k] = LoRALinear(layer, r, alpha, seed=seed + k)
    return new


def merge_lora(model):
    """LoRALinear を、差分を足しこんだ Linear に戻した、新しいモデルを返す。"""
    new = copy.copy(model)
    new.layers = [layer.merge() if isinstance(layer, LoRALinear) else layer for layer in model.layers]
    return new


def finetune(model, train_xy, evals, steps, rng, lr=1e-3, every=100, batch=128):
    """train_xy で学習しながら、every 回ごとに evals（名前 → (X, y)）の損失を測る。

    [{"step": 0, 名前: 損失, ...}, ...] を返す（step 0 は学習の前）。
    """
    X, y = train_xy
    opt = lm.Adam(lr)
    history = [{"step": 0, **{k: lm.evaluate(model, *v) for k, v in evals.items()}}]
    for s in range(every, steps + 1, every):
        lm.train(model, X, y, every, rng, batch=batch, opt=opt)
        history.append({"step": s, **{k: lm.evaluate(model, *v) for k, v in evals.items()}})
    return history
