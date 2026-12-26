"""次のトークンの選び方（A01-AIML-009-H1 の模範解答）。"""

import numpy as np


def probs(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    """logits を温度で割ってから softmax する。温度0は、いちばん大きいものだけ1にする。"""
    z = np.asarray(logits, dtype=np.float64)
    if temperature == 0:
        p = np.zeros_like(z)
        p[np.argmax(z)] = 1.0
        return p
    z = z / temperature
    e = np.exp(z - z.max())
    return e / e.sum()


def top_k(p: np.ndarray, k: int) -> np.ndarray:
    """確率の高い k 個だけを残し、合計1にし直す。同じ確率なら番号の小さいほうを残す。"""
    keep = np.argsort(-p, kind="stable")[:k]
    out = np.zeros_like(p)
    out[keep] = p[keep]
    return out / out.sum()


def top_p(p: np.ndarray, threshold: float) -> np.ndarray:
    """確率の高い順に足していき、合計が threshold 以上になるまでのトークンを残す（最低1個）。"""
    order = np.argsort(-p, kind="stable")
    cum = np.cumsum(p[order])
    n = int(np.searchsorted(cum, threshold) + 1)
    keep = order[:n]
    out = np.zeros_like(p)
    out[keep] = p[keep]
    return out / out.sum()


def choose(logits: np.ndarray, rng: np.random.Generator, temperature: float = 1.0,
           k: int | None = None, threshold: float | None = None) -> int:
    """温度 → top-k → top-p の順にかけて、1つ選ぶ。"""
    p = probs(logits, temperature)
    if k is not None:
        p = top_k(p, k)
    if threshold is not None:
        p = top_p(p, threshold)
    return int(rng.choice(len(p), p=p))
