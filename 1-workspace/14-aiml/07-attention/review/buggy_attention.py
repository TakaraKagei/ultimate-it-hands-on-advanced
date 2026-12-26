"""後輩の山田さんが書いた Attention（A01-AIML-007-R1 で調べる対象）。

「動くし、形も合っている。でも、小さな GPT に使ったら、学習のときだけ妙に成績が良くて、文を作らせると全然だめ」とのこと。
"""

import numpy as np


def softmax(x, axis=-1):
    e = np.exp(x - np.max(x, axis=axis, keepdims=True))
    return e / np.sum(e, axis=axis, keepdims=True)


def causal_mask(n):
    return np.tril(np.ones((n, n), dtype=bool))


def attention(Q, K, V, mask=None):
    scores = Q @ K.T / np.sqrt(Q.shape[-1])
    weights = softmax(scores, axis=0)
    if mask is not None:
        weights = weights * mask
    return weights @ V, weights
