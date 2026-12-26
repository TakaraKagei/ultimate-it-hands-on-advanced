"""メニュー表から値段を引く Attention を、学習なしで設計する（A01-AIML-007-H2 の模範解答）。

列は「商品=値段」のトークンが並び、最後に「?商品」のトークンが来る。最後の位置の出力で値段を答える。
トークンのベクトル（27次元）：
  0〜7   ：「商品=値段」トークンの商品（one-hot）
  8〜17  ：「商品=値段」トークンの値段（one-hot）
  18     ：質問のトークンなら1
  19〜26 ：質問のトークンの商品（one-hot）
"""

import numpy as np

from attention import attention

N_ITEMS, N_PRICES, DIM = 8, 10, 27


def embed(seq: list[tuple]) -> np.ndarray:
    """("pair", 商品, 値段) と ("query", 商品) のリストを、(長さ, 27) の配列にする。"""
    X = np.zeros((len(seq), DIM))
    for i, tok in enumerate(seq):
        if tok[0] == "pair":
            X[i, tok[1]] = 1
            X[i, 8 + tok[2]] = 1
        else:
            X[i, 18] = 1
            X[i, 19 + tok[1]] = 1
    return X


def make_weights(scale: float = 10.0) -> dict[str, np.ndarray]:
    """Q＝探している商品、K＝自分の商品（見出し）、V＝自分の値段（中身）になるように設計する。"""
    W_q = np.zeros((DIM, N_ITEMS))
    W_k = np.zeros((DIM, N_ITEMS))
    W_v = np.zeros((DIM, N_PRICES))
    for i in range(N_ITEMS):
        W_q[19 + i, i] = scale       # 質問の商品 → 探している商品
        W_k[i, i] = 1.0              # 「商品=値段」の商品 → 見出し
    for p in range(N_PRICES):
        W_v[8 + p, p] = 1.0          # 「商品=値段」の値段 → 中身
    return {"W_q": W_q, "W_k": W_k, "W_v": W_v}


def answer(seq: list[tuple], weights: dict[str, np.ndarray]) -> tuple[int, np.ndarray]:
    """最後の位置（質問）から列全体を見て、値段の番号と、注意の重み（長さ）を返す。"""
    X = embed(seq)
    out, w = attention(X[-1:] @ weights["W_q"], X @ weights["W_k"], X @ weights["W_v"])
    return int(np.argmax(out[0])), w[0]
