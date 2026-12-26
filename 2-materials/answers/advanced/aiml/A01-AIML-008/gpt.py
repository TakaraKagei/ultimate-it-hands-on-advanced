"""小さな GPT（A01-AIML-008-H1 の模範解答）。tensor.py（最初からあるファイル）を使う。

cfg は辞書：vocab（語彙の数）、ctx（一度に読む長さ）、d（埋め込みの次元）、n_heads、n_layers。
"""

import numpy as np

from tensor import Tensor, cross_entropy, layer_norm, take


def init(cfg: dict, seed: int = 0) -> dict[str, Tensor]:
    rng = np.random.default_rng(seed)
    V, T, d, L = cfg["vocab"], cfg["ctx"], cfg["d"], cfg["n_layers"]

    def normal(*shape, std=0.02):
        return Tensor(rng.normal(0, std, shape))

    P = {"tok": normal(V, d), "pos": normal(T, d)}
    for l in range(L):
        P[f"{l}.ln1.g"], P[f"{l}.ln1.b"] = Tensor(np.ones(d)), Tensor(np.zeros(d))
        for name in ("W_q", "W_k", "W_v"):
            P[f"{l}.{name}"] = normal(d, d)
        P[f"{l}.W_o"] = normal(d, d, std=0.02 / np.sqrt(2 * L))
        P[f"{l}.ln2.g"], P[f"{l}.ln2.b"] = Tensor(np.ones(d)), Tensor(np.zeros(d))
        P[f"{l}.W_1"], P[f"{l}.b_1"] = normal(d, 4 * d), Tensor(np.zeros(4 * d))
        P[f"{l}.W_2"], P[f"{l}.b_2"] = normal(4 * d, d, std=0.02 / np.sqrt(2 * L)), Tensor(np.zeros(d))
    P["ln_f.g"], P["ln_f.b"] = Tensor(np.ones(d)), Tensor(np.zeros(d))
    P["W_out"] = normal(d, V)
    return P


def attention(P: dict, l: int, h: Tensor, n_heads: int) -> tuple[Tensor, np.ndarray]:
    """因果マスク付きのマルチヘッド注意（14章07と同じ計算を、Tensor で書く）。"""
    B, T, d = h.shape
    dh = d // n_heads

    def split(x: Tensor) -> Tensor:            # (B, T, d) → (B, ヘッド, T, dh)
        return x.reshape(B, T, n_heads, dh).transpose(0, 2, 1, 3)

    q, k, v = split(h @ P[f"{l}.W_q"]), split(h @ P[f"{l}.W_k"]), split(h @ P[f"{l}.W_v"])
    future = ~np.tril(np.ones((T, T), dtype=bool))
    w = ((q @ k.transpose(0, 1, 3, 2)) * (1 / np.sqrt(dh))).masked_fill(future, -np.inf).softmax(-1)
    o = (w @ v).transpose(0, 2, 1, 3).reshape(B, T, d)
    return o @ P[f"{l}.W_o"], w.data


def forward(P: dict, cfg: dict, idx: np.ndarray) -> tuple[Tensor, list[np.ndarray]]:
    """idx（B, T）の番号から、次のトークンの点数 logits（B, T, vocab）と、層ごとの注意の重みを返す。"""
    B, T = idx.shape
    x = take(P["tok"], idx) + take(P["pos"], np.arange(T))
    weights = []
    for l in range(cfg["n_layers"]):
        a, w = attention(P, l, layer_norm(x, P[f"{l}.ln1.g"], P[f"{l}.ln1.b"]), cfg["n_heads"])
        x = x + a
        h = layer_norm(x, P[f"{l}.ln2.g"], P[f"{l}.ln2.b"])
        x = x + ((h @ P[f"{l}.W_1"] + P[f"{l}.b_1"]).gelu() @ P[f"{l}.W_2"] + P[f"{l}.b_2"])
        weights.append(w)
    x = layer_norm(x, P["ln_f.g"], P["ln_f.b"])
    return x @ P["W_out"], weights


def loss(P: dict, cfg: dict, idx: np.ndarray, targets: np.ndarray) -> Tensor:
    logits, _ = forward(P, cfg, idx)
    return cross_entropy(logits, targets)


def n_params(P: dict) -> int:
    return sum(p.data.size for p in P.values())
