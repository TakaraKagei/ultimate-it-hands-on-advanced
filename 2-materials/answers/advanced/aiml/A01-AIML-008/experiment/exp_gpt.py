"""小さな GPT を、14章05のデータで学習させる。教材の図のための実験（10分ほどかかる）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-008/experiment/exp_gpt.py
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path[:0] = [str(HERE.parent), str(ROOT / "1-workspace/14-aiml/08-tiny-gpt"), str(HERE.parents[1] / "A01-AIML-005")]
import bpe  # noqa: E402
import gpt  # noqa: E402
import tokviz  # noqa: E402
import train  # noqa: E402

DATA = ROOT / "1-workspace/14-aiml/05-tokenizer/data"
VOCAB = 512
PROMPT = "こもれび珈琲の"


def run(a, b, tok, cfg, steps, *, samples_at=(), seed=0):
    rng = np.random.default_rng(seed)
    P = gpt.init(cfg, seed)
    opt = train.Adam(P, lr=3e-3)
    curve, samples, recent = [], {}, []
    t0 = time.perf_counter()

    def sample(step):
        ids = train.generate(P, cfg, tok.encode(PROMPT), 40, np.random.default_rng(0))
        samples[step] = tok.decode(ids)

    if 0 in samples_at:
        sample(0)
    for step in range(1, steps + 1):
        x, y = train.get_batch(a, cfg["ctx"], 32, rng)
        opt.zero_grad()
        L = gpt.loss(P, cfg, x, y)
        L.backward()
        opt.step()
        recent.append(float(L.data))
        if step % 100 == 0:
            curve.append({"step": step, "train": float(np.mean(recent)), "eval": train.evaluate(P, cfg, b)})
            recent = []
        if step in samples_at:
            sample(step)
    sec = time.perf_counter() - t0
    best = min(curve, key=lambda c: c["eval"])
    print(cfg, "best", best, "last", curve[-1], f"{sec:.0f}s", flush=True)
    return P, {"cfg": cfg, "curve": curve, "samples": samples, "sec": sec, "params": gpt.n_params(P)}


def head_stats(P, cfg, b):
    rng = np.random.default_rng(5)
    x, _ = train.get_batch(b, cfg["ctx"], 16, rng)
    _, weights = gpt.forward(P, cfg, x)
    stats = []
    for l, w in enumerate(weights):             # w: (B, H, T, T)
        T = w.shape[-1]
        for h in range(w.shape[1]):
            m = w[:, h]
            prev = float(np.mean([m[:, t, t - 1].mean() for t in range(1, T)]))
            self_ = float(np.mean([m[:, t, t].mean() for t in range(1, T)]))
            first = float(np.mean([m[:, t, 0].mean() for t in range(1, T)]))
            stats.append({"layer": l, "head": h, "prev": prev, "self": self_, "first": first})
    return stats


def main() -> None:
    tr = (DATA / "train.txt").read_text(encoding="utf-8")
    te = (DATA / "test.txt").read_text(encoding="utf-8")
    tok = bpe.BPE()
    tok.train(tr, VOCAB)
    a, b = np.array(tok.encode(tr)), np.array(tok.encode(te))
    print("tokens", len(a), len(b), flush=True)
    out = {"tokens": [len(a), len(b)], "vocab": VOCAB, "prompt": PROMPT}

    base = dict(vocab=VOCAB, ctx=64, d=64, n_heads=4, n_layers=2)
    P, out["main"] = run(a, b, tok, base, 4000, samples_at=(0, 100, 300, 500, 1000, 4000))

    # 注意の重み：1つの文で
    sent = "このレッスンでは、ファイルを作って、コードを書きます。次に、このファイルのコードを動かします。"
    ids = np.array([tok.encode(sent)])
    _, weights = gpt.forward(P, base, ids)
    out["attn_sentence"] = {"pieces": tokviz.pieces(tok, sent), "ids": ids[0].tolist(),
                            "weights": [w[0].tolist() for w in weights]}
    out["head_stats"] = head_stats(P, base, b)

    out["compare"] = []
    for cfg in (dict(base, n_layers=0), dict(base, n_layers=1), dict(base, ctx=8)):
        _, r = run(a, b, tok, cfg, 4000)
        out["compare"].append(r)
    (HERE / "gpt.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
