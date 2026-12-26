"""Attention の計算の重さ（長さの2乗）と、√d で割る理由を測る。教材の図のための実験。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-007/experiment/exp_cost.py
"""

import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from attention import attention, causal_mask, softmax  # noqa: E402


def main() -> None:
    rng = np.random.default_rng(0)
    cost = []
    for n in [256, 512, 1024, 2048, 4096]:
        Q, K, V = (rng.normal(size=(n, 64)) for _ in range(3))
        mask = causal_mask(n)
        times = []
        for _ in range(5):
            t = time.perf_counter()
            attention(Q, K, V, mask)
            times.append(time.perf_counter() - t)
        cost.append({"n": n, "s": statistics.median(times), "weights_mb": n * n * 8 / 1e6})
        print(cost[-1])
    scale = []
    for d in [4, 16, 64, 256, 1024]:
        Q, K = rng.normal(size=(500, d)), rng.normal(size=(64, d))
        raw = Q @ K.T
        row = {"d": d, "score_std": float(raw.std())}
        for name, s in [("scaled", raw / np.sqrt(d)), ("unscaled", raw)]:
            w = softmax(s, axis=1)
            row[name + "_max"] = float(np.mean(w.max(axis=1)))
            row[name + "_entropy"] = float(np.mean(-np.sum(w * np.log(w + 1e-30), axis=1)))
        scale.append(row)
        print(row)
    (HERE / "cost.json").write_text(json.dumps({"cost": cost, "scale": scale}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
