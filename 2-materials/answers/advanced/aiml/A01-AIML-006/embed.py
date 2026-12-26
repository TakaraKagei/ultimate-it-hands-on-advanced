"""商品の埋め込みを、NumPyで学習する（A01-AIML-006-H1 の模範解答）。

同じ注文に入った2つの商品を「近くに出てきた組」とし、word2vec と同じ方法（ネガティブサンプリング）で学ぶ。
"""

import csv
from collections import Counter
from pathlib import Path

import numpy as np


def load_orders(path: str | Path) -> list[list[str]]:
    with open(path, encoding="utf-8") as f:
        return [row["items"].split() for row in csv.DictReader(f)]


def build_vocab(orders: list[list[str]]) -> tuple[list[str], dict[str, int], np.ndarray]:
    """商品の一覧（多い順、同じなら名前順）、商品→番号の辞書、商品ごとの出てきた回数を返す。"""
    counts = Counter(x for order in orders for x in order)
    items = sorted(counts, key=lambda x: (-counts[x], x))
    index = {x: i for i, x in enumerate(items)}
    return items, index, np.array([counts[x] for x in items], dtype=float)


def make_pairs(orders: list[list[str]], index: dict[str, int]) -> np.ndarray:
    """同じ注文の中の、違う2つの商品の組（順番つき）を、すべて (組の数 × 2) の配列で返す。"""
    pairs = [(index[a], index[b]) for order in orders for a in order for b in order if a != b]
    return np.array(pairs, dtype=np.int64)


def init(n_items: int, dim: int, seed: int = 0) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    return {"W_in": rng.normal(0, 0.1, (n_items, dim)), "W_out": rng.normal(0, 0.1, (n_items, dim))}


def loss_and_grads(params: dict, centers: np.ndarray, contexts: np.ndarray, negatives: np.ndarray):
    """ネガティブサンプリングの損失（組ごとの平均）と、勾配を返す。

    本物の組（center, context）は近く（内積を大きく）、
    でたらめに選んだ組（center, negative）は遠く（内積を小さく）なるように学ぶ。
    """
    W_in, W_out = params["W_in"], params["W_out"]
    B = len(centers)
    v = W_in[centers]                        # B × d
    u = W_out[contexts]                      # B × d
    un = W_out[negatives]                    # B × k × d
    s_pos = np.sum(v * u, axis=1)            # B
    s_neg = np.einsum("bd,bkd->bk", v, un)   # B × k
    # −log σ(x) = log(1 + e^(−x))。np.logaddexp で、大きな数でもあふれないように計算する
    loss = float(np.mean(np.logaddexp(0, -s_pos) + np.sum(np.logaddexp(0, s_neg), axis=1)))
    g_pos = (1 / (1 + np.exp(-s_pos)) - 1) / B          # ∂loss/∂s_pos
    g_neg = (1 / (1 + np.exp(-s_neg))) / B              # ∂loss/∂s_neg
    dv = g_pos[:, None] * u + np.einsum("bk,bkd->bd", g_neg, un)
    dW_in = np.zeros_like(W_in)
    dW_out = np.zeros_like(W_out)
    np.add.at(dW_in, centers, dv)
    np.add.at(dW_out, contexts, g_pos[:, None] * v)
    np.add.at(dW_out, negatives, g_neg[:, :, None] * v[:, None, :])
    return loss, {"W_in": dW_in, "W_out": dW_out}


def train(pairs, counts, *, dim=16, k=5, lr=1.0, epochs=10, batch=256, seed=0):
    """組を混ぜて少しずつ学習する。(params, 回ごとの平均の損失のリスト) を返す。"""
    rng = np.random.default_rng(seed)
    params = init(len(counts), dim, seed)
    probs = counts ** 0.75
    probs /= probs.sum()
    history = []
    for _ in range(epochs):
        order = rng.permutation(len(pairs))
        total = 0.0
        for start in range(0, len(pairs), batch):
            idx = order[start:start + batch]
            neg = rng.choice(len(counts), size=(len(idx), k), p=probs)
            loss, grads = loss_and_grads(params, pairs[idx, 0], pairs[idx, 1], neg)
            total += loss * len(idx)
            for name in params:
                params[name] -= lr * grads[name]
        history.append(total / len(pairs))
    return params, history
