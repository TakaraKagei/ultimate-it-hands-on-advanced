"""後輩の山田さんが書いた「似ている商品」を探すコード（A01-AIML-006-R1 で調べる対象）。

「だいたい合っているけど、アイスラテに似た商品の2位が、アイスラテ自身になる」とのこと。
"""

import numpy as np


def normalize(E):
    norm = np.linalg.norm(E, axis=0, keepdims=True)
    return E / np.where(norm == 0, 1, norm)


def cosine_matrix(E):
    N = normalize(E)
    return N @ N.T


def most_similar(E, items, query, k=5):
    sims = cosine_matrix(E)[items.index(query)]
    order = np.argsort(-sims)
    return [(items[i], float(sims[i])) for i in order[:k]]
