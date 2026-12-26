"""後輩の山田さんが書いた、次のトークンの選び方（A01-AIML-009-R1 で調べる対象）。

「温度をいくつにしても、文の雰囲気が変わらない。それと、top-p を0.5にすると、ときどきエラーで止まる」とのこと。
"""

import numpy as np


def probs(logits, temperature=1.0):
    z = np.asarray(logits, dtype=np.float64)
    e = np.exp(z - z.max())
    p = e / e.sum()
    p = p / temperature
    return p / p.sum()


def top_k(p, k):
    keep = np.argsort(-p, kind="stable")[:k]
    out = np.zeros_like(p)
    out[keep] = p[keep]
    return out / out.sum()


def top_p(p, threshold):
    order = np.argsort(-p, kind="stable")
    cum = np.cumsum(p[order])
    n = int(np.sum(cum < threshold))
    keep = order[:n]
    out = np.zeros_like(p)
    out[keep] = p[keep]
    return out / out.sum()


def choose(logits, rng, temperature=1.0, k=None, threshold=None):
    p = probs(logits, temperature)
    if k is not None:
        p = top_k(p, k)
    if threshold is not None:
        p = top_p(p, threshold)
    return int(rng.choice(len(p), p=p))
