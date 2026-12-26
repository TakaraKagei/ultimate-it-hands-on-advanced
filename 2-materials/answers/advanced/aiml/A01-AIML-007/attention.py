"""Attention（自己注意）を NumPy で書く（A01-AIML-007-H1 の模範解答）。"""

import numpy as np


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """最大値を引いてから exp する（大きな数でもあふれない）。-inf は重み0になる。"""
    x = x - np.max(x, axis=axis, keepdims=True)
    e = np.exp(x)
    return e / np.sum(e, axis=axis, keepdims=True)


def causal_mask(n: int) -> np.ndarray:
    """n × n。自分より後ろ（未来）の位置は False。"""
    return np.tril(np.ones((n, n), dtype=bool))


def attention(Q: np.ndarray, K: np.ndarray, V: np.ndarray, mask: np.ndarray | None = None):
    """スケール付き内積注意。Q: (n, d)、K: (m, d)、V: (m, dv)。出力 (n, dv) と重み (n, m) を返す。"""
    scores = Q @ K.T / np.sqrt(Q.shape[-1])
    if mask is not None:
        scores = np.where(mask, scores, -np.inf)
    weights = softmax(scores, axis=-1)
    return weights @ V, weights


def multi_head(X: np.ndarray, params: dict[str, np.ndarray], n_heads: int, causal: bool = True):
    """マルチヘッド注意。X: (n, d)。W_q・W_k・W_v・W_o は (d, d)。出力 (n, d) と、ヘッドごとの重み (n_heads, n, n) を返す。"""
    n, d = X.shape
    dh = d // n_heads
    Q, K, V = X @ params["W_q"], X @ params["W_k"], X @ params["W_v"]
    mask = causal_mask(n) if causal else None
    outs, weights = [], []
    for h in range(n_heads):
        s = slice(h * dh, (h + 1) * dh)
        o, w = attention(Q[:, s], K[:, s], V[:, s], mask)
        outs.append(o)
        weights.append(w)
    return np.concatenate(outs, axis=1) @ params["W_o"], np.stack(weights)
