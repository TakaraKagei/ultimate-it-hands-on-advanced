"""埋め込みで、似ている商品を探す（A01-AIML-006-H2 の模範解答）。"""

import numpy as np


def normalize(E: np.ndarray) -> np.ndarray:
    """各行の長さを1にそろえる（長さ0の行は0のまま）。"""
    norm = np.linalg.norm(E, axis=1, keepdims=True)
    return E / np.where(norm == 0, 1, norm)


def cosine_matrix(E: np.ndarray) -> np.ndarray:
    """すべての組のコサイン類似度の表（商品の数 × 商品の数）。"""
    N = normalize(E)
    return N @ N.T


def most_similar(E: np.ndarray, items: list[str], query: str, k: int = 5) -> list[tuple[str, float]]:
    """query とコサイン類似度が高い順に k 個。query 自身は入れない。"""
    sims = cosine_matrix(E)[items.index(query)]
    order = [i for i in np.argsort(-sims, kind="stable") if items[i] != query]
    return [(items[i], float(sims[i])) for i in order[:k]]


def precision_at_k(E: np.ndarray, items: list[str], category: dict[str, str], k: int = 2) -> float:
    """すべての商品について「似ている上位 k 個のうち、同じ種類の商品の割合」を求め、その平均を返す。"""
    scores = [sum(category[x] == category[q] for x, _ in most_similar(E, items, q, k)) / k for q in items]
    return float(np.mean(scores))
