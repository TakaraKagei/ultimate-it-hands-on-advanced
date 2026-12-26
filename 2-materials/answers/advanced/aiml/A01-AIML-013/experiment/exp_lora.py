"""小さな言語モデルを、お店の文章に合わせる。教材の図のための実験（2分ほど）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-013/experiment/exp_lora.py
"""

import copy
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WORK = ROOT / "1-workspace/14-aiml/13-lora"
sys.path[:0] = [str(HERE.parent), str(WORK)]
import finetune as F  # noqa: E402
import lm  # noqa: E402
from lora import LoRALinear  # noqa: E402

PROMPTS = ["こもれび珈琲の", "ポイントは"]


def main():
    read = lambda f: (WORK / "data" / f).read_text(encoding="utf-8")  # noqa: E731
    G, Gt, S, St = (read(f) for f in ("general_train.txt", "general_test.txt", "shop_train.txt", "shop_test.txt"))
    vocab = lm.Vocab([G])
    W = lambda t: lm.windows(vocab.encode(t), 8)  # noqa: E731
    ev = {"general": W(Gt), "shop": W(St)}
    out = {"chars": {"general_train": len(G), "shop_train": len(S), "shop_test": len(St)},
           "unk_shop": float(np.mean(vocab.encode(St) == 0)), "vocab": len(vocab)}

    base = lm.LM(len(vocab), dim=16, hidden=128)
    t0 = time.perf_counter()
    pre = F.finetune(base, W(G), ev, 6000, np.random.default_rng(0), every=500)
    out["pretrain"] = pre
    # 一般の文章の評価がいちばん低かった回数（4,000回）で止めたモデルを、元のモデルにする
    base = lm.LM(len(vocab), dim=16, hidden=128)
    lm.train(base, *W(G), 4000, np.random.default_rng(0))
    out["base"] = {k: lm.evaluate(base, *v) for k, v in ev.items()}
    out["base_params"] = base.n_trainable()
    print("pretrain", round(time.perf_counter() - t0, 1), out["base"], flush=True)

    def samples(model):
        return {p: [lm.generate(model, vocab, p, 30, np.random.default_rng(s)) for s in range(3)] for p in PROMPTS}

    out["samples"] = {"base": samples(base)}
    methods = [("全部（学習率0.0001）", lambda: copy.deepcopy(base), 1e-4),
               ("全部（学習率0.001）", lambda: copy.deepcopy(base), 1e-3),
               ("LoRA r＝1", lambda: F.add_lora(base, 1), 1e-3),
               ("LoRA r＝4", lambda: F.add_lora(base, 4), 1e-3),
               ("LoRA r＝16", lambda: F.add_lora(base, 16), 1e-3)]
    out["methods"] = []
    models = {}
    for name, make, lr in methods:
        m = make()
        h = F.finetune(m, W(S), ev, 1500, np.random.default_rng(1), lr=lr, every=50)
        best = min(h, key=lambda r: r["shop"])
        matched = {str(th): next(({"step": r["step"], "general": r["general"]} for r in h if r["shop"] <= th), None)
                   for th in (5.0, 4.8, 4.6)}
        out["methods"].append({"name": name, "lr": lr, "n": m.n_trainable(), "history": h, "best": best, "matched": matched})
        print(name, m.n_trainable(), {k: round(v, 3) for k, v in best.items()}, matched, flush=True)

    # 一番良かったところで止めたモデルを作り直して、文を作る・差分を調べる
    full = copy.deepcopy(base)
    lm.train(full, *W(S), 1000, np.random.default_rng(1), lr=1e-4)
    lora4 = F.add_lora(base, 4)
    lm.train(lora4, *W(S), 400, np.random.default_rng(1), lr=1e-3)
    out["samples"]["full"] = samples(full)
    out["samples"]["lora4"] = samples(lora4)

    # 合体（merge）しても同じ答えか
    merged = F.merge_lora(lora4)
    X = ev["shop"][0][:500]
    out["merge_diff"] = float(np.abs(lora4.forward(X) - merged.forward(X)).max())
    out["merge_types"] = [type(layer).__name__ for layer in merged.layers]

    # 全部を学習したときの差分は、ランクが低いか
    out["svd"] = []
    for k in (1, 3, 5):
        dW = full.layers[k].W - base.layers[k].W
        s = np.linalg.svd(dW, compute_uv=False)
        energy = np.cumsum(s ** 2) / np.sum(s ** 2)
        out["svd"].append({"layer": k, "shape": list(dW.shape), "s": s[:40].tolist(),
                           "energy": {str(r): float(energy[r - 1]) for r in (1, 4, 16, 64)}})
    out["truncate"] = []
    for r in (1, 4, 16, 64, 128):
        m = copy.deepcopy(base)
        for k in (1, 3, 5):
            dW = full.layers[k].W - base.layers[k].W
            U, s, Vt = np.linalg.svd(dW, full_matrices=False)
            m.layers[k].W = base.layers[k].W + (U[:, :r] * s[:r]) @ Vt[:r]
            m.layers[k].b = full.layers[k].b.copy()
            m.layers[k].params = [m.layers[k].W, m.layers[k].b]
        m.layers[0].W[:] = full.layers[0].W
        out["truncate"].append({"r": r, **{k: lm.evaluate(m, *v) for k, v in ev.items()}})
    out["full_best"] = {k: lm.evaluate(full, *v) for k, v in ev.items()}
    print("svd", [(d["layer"], {k: round(v, 3) for k, v in d["energy"].items()}) for d in out["svd"]])
    print("truncate", [(t["r"], round(t["shop"], 3), round(t["general"], 3)) for t in out["truncate"]], out["full_best"])
    print("merge", out["merge_diff"])
    for k, v in out["samples"].items():
        print(k, v[PROMPTS[0]][0], "|", v[PROMPTS[1]][0])
    (HERE / "lora.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
