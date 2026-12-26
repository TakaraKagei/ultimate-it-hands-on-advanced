"""小さな拡散モデルを学習させて測る。教材の図のための実験（3分ほど）。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-012/experiment/exp_diffusion.py
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WORK = ROOT / "1-workspace/14-aiml/12-diffusion"
sys.path[:0] = [str(HERE.parent), str(WORK)]
import diffusion as D  # noqa: E402
import net as N  # noqa: E402
import shapes  # noqa: E402
import train as Tr  # noqa: E402


def r(a, k=600):
    return np.round(a[:k], 3).tolist()


def main():
    sch = D.schedule()
    rng = np.random.default_rng(0)
    pts, lab = shapes.dataset(4000, rng)
    refs = {0: shapes.cup(3000, np.random.default_rng(9), noise=0), 1: shapes.bean(3000, np.random.default_rng(9), noise=0)}
    out = {"T": sch["T"], "beta_end": float(sch["betas"][-1]), "signal": {}}
    out["data"] = {"cup": r(pts[lab == 0]), "bean": r(pts[lab == 1])}

    # 雑音を足していく
    ts = [0, 20, 50, 100, 150, 199]
    eps = np.random.default_rng(3).normal(size=pts.shape)
    out["forward"] = {str(t): r(D.add_noise(pts, np.full(len(pts), t), eps, sch)) for t in ts}
    out["forward_labels"] = lab[:600].tolist()
    out["signal"] = {str(t): float(np.sqrt(sch["alpha_bar"][t])) for t in ts}

    # 学習（途中で測りながら）
    net = N.Net(T=sch["T"], hidden=256)
    losses, checks = [], []
    done, total = 0, 40000
    for stop in (500, 1000, 2000, 5000, 10000, 20000, 30000, 40000):
        lr = 1e-3 if stop <= 30000 else 3e-4
        t0 = time.perf_counter()
        losses += Tr.train(net, pts, lab, sch, stop - done, rng, lr=lr)
        done = stop
        g, _ = D.sample(Tr.guided(net, 0, 1), 800, sch, np.random.default_rng(1))
        q = Tr.quality(g, refs[0])
        checks.append({"steps": stop, **q, "sample": r(g, 400)})
        print(stop, round(time.perf_counter() - t0, 1), round(float(np.mean(losses[-200:])), 4), q, flush=True)
    out["loss"] = [float(np.mean(losses[i:i + 200])) for i in range(0, total, 200)]
    out["checks"] = checks

    # 雑音から形へ
    keep = (199, 150, 100, 60, 30, 10)
    out["reverse"] = {}
    for label in (0, 1):
        x, snaps = D.sample(Tr.guided(net, label, 1), 800, sch, np.random.default_rng(2), keep=keep)
        out["reverse"][str(label)] = {**{str(t): r(v) for t, v in snaps.items()}, "0": r(x)}

    # ガイダンスの強さ
    out["guidance"] = []
    for w in (0, 0.5, 1, 2, 3, 5):
        row = {"w": w}
        for label in (0, 1):
            g, _ = D.sample(Tr.guided(net, label, w), 1000, sch, np.random.default_rng(1))
            row[str(label)] = {**Tr.quality(g, refs[label]), "sample": r(g, 500)}
        out["guidance"].append(row)
        print("w", w, {k: {m: round(v[m], 4) for m in ("precision", "coverage")} for k, v in row.items() if k != "w"}, flush=True)

    # ラベルなし
    g, _ = D.sample(Tr.guided(net, N.NONE, 0), 1000, sch, np.random.default_rng(1))
    both = np.concatenate([refs[0], refs[1]])
    dc, db = Tr.nearest(g, refs[0]), Tr.nearest(g, refs[1])
    out["uncond"] = {"sample": r(g, 600), **Tr.quality(g, both),
                     "near_cup": float(np.mean(dc < db)), "far": float(np.mean(np.minimum(dc, db) > 0.1))}

    t0 = time.perf_counter()
    D.sample(Tr.guided(net, 0, 1), 1000, sch, np.random.default_rng(5))
    out["sample_time"] = time.perf_counter() - t0
    out["n_params"] = int(sum(p.size for p in net.W + net.b))
    (HERE / "diffusion.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print("uncond", {k: v for k, v in out["uncond"].items() if k != "sample"}, "time", out["sample_time"], "params", out["n_params"])


if __name__ == "__main__":
    main()
