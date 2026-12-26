"""メニュー表から値段を引く問題を、1層の Attention に学習させる。教材の図のための実験。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-007/experiment/exp_train.py

トークン：「商品=値段」80種類（商品8 × 値段10）＋「?商品」8種類。列は「商品=値段」5つ＋質問1つ。
モデル：埋め込み → 最後の位置（質問）から注意 → 値段10個のどれかを当てる。勾配は手で書く。
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from attention import softmax  # noqa: E402

N_ITEMS, N_PRICES, N_PAIRS = 8, 10, 5
VOCAB = N_ITEMS * N_PRICES + N_ITEMS


def batch(rng, B):
    toks = np.zeros((B, N_PAIRS + 1), dtype=np.int64)
    ans = np.zeros(B, dtype=np.int64)
    where = np.zeros(B, dtype=np.int64)
    for b in range(B):
        items = rng.choice(N_ITEMS, N_PAIRS, replace=False)
        prices = rng.integers(0, N_PRICES, N_PAIRS)
        q = rng.integers(0, N_PAIRS)
        toks[b, :N_PAIRS] = items * N_PRICES + prices
        toks[b, -1] = N_ITEMS * N_PRICES + items[q]
        ans[b], where[b] = prices[q], q
    return toks, ans, where


def init(rng, d=32, dk=16):
    s = lambda *shape: rng.normal(0, 1 / np.sqrt(shape[0]), shape)  # noqa: E731
    return {"E": rng.normal(0, 1, (VOCAB, d)), "W_q": s(d, dk), "W_k": s(d, dk), "W_v": s(d, d),
            "W_o": s(d, N_PRICES), "b_o": np.zeros(N_PRICES)}


def forward_backward(P, toks, ans):
    B = len(toks)
    X = P["E"][toks]
    dk = P["W_q"].shape[1]
    q = X[:, -1] @ P["W_q"]
    K = X @ P["W_k"]
    V = X @ P["W_v"]
    s = np.einsum("bk,bnk->bn", q, K) / np.sqrt(dk)
    a = softmax(s, axis=1)
    o = np.einsum("bn,bnv->bv", a, V)
    logits = o @ P["W_o"] + P["b_o"]
    p = softmax(logits, axis=1)
    loss = float(-np.mean(np.log(p[np.arange(B), ans] + 1e-12)))
    acc = float(np.mean(np.argmax(p, axis=1) == ans))
    dlog = p.copy()
    dlog[np.arange(B), ans] -= 1
    dlog /= B
    g = {"W_o": o.T @ dlog, "b_o": dlog.sum(0)}
    do = dlog @ P["W_o"].T
    da = np.einsum("bv,bnv->bn", do, V)
    dV = np.einsum("bn,bv->bnv", a, do)
    ds = a * (da - np.sum(a * da, axis=1, keepdims=True))
    dq = np.einsum("bn,bnk->bk", ds, K) / np.sqrt(dk)
    dK = np.einsum("bn,bk->bnk", ds, q) / np.sqrt(dk)
    g["W_q"] = X[:, -1].T @ dq
    g["W_k"] = np.einsum("bnd,bnk->dk", X, dK)
    g["W_v"] = np.einsum("bnd,bnv->dv", X, dV)
    dX = dK @ P["W_k"].T + dV @ P["W_v"].T
    dX[:, -1] += dq @ P["W_q"].T
    g["E"] = np.zeros_like(P["E"])
    np.add.at(g["E"], toks, dX)
    return loss, acc, a, g


def gradcheck(rng):
    P = init(rng, d=6, dk=4)
    toks, ans, _ = batch(rng, 4)
    _, _, _, g = forward_backward(P, toks, ans)
    worst = 0.0
    for name in P:
        for idx in list(np.ndindex(P[name].shape))[:40]:
            old = P[name][idx]
            P[name][idx] = old + 1e-6
            up = forward_backward(P, toks, ans)[0]
            P[name][idx] = old - 1e-6
            down = forward_backward(P, toks, ans)[0]
            P[name][idx] = old
            num = (up - down) / 2e-6
            worst = max(worst, abs(num - g[name][idx]) / max(1e-8, abs(num) + abs(g[name][idx])))
    return worst


def main() -> None:
    rng = np.random.default_rng(7)
    print("gradcheck worst relative error:", gradcheck(np.random.default_rng(0)))
    P = init(rng)
    m = {k: np.zeros_like(v) for k, v in P.items()}
    v = {k: np.zeros_like(v) for k, v in P.items()}
    lr, b1, b2 = 0.01, 0.9, 0.999
    test_toks, test_ans, test_where = batch(np.random.default_rng(123), 2000)
    curve = []
    snaps = {}
    for step in range(1, 8001):
        toks, ans, _ = batch(rng, 128)
        loss, acc, _, g = forward_backward(P, toks, ans)
        for k in P:   # Adam
            m[k] = b1 * m[k] + (1 - b1) * g[k]
            v[k] = b2 * v[k] + (1 - b2) * g[k] ** 2
            P[k] -= lr * (m[k] / (1 - b1 ** step)) / (np.sqrt(v[k] / (1 - b2 ** step)) + 1e-8)
        if step in (1, 10, 30, 100, 300, 1000, 8000) or step % 100 == 0:
            tl, ta, a, _ = forward_backward(P, test_toks, test_ans)
            on_right = float(np.mean(a[np.arange(len(a)), test_where]))
            curve.append({"step": step, "train_loss": loss, "test_loss": tl, "test_acc": ta, "attn_on_right": on_right})
            if step in (10, 100, 1000, 8000):
                snaps[step] = a[:8].tolist()
            if step in (1, 100, 1000, 3000, 8000):
                print(step, round(tl, 3), round(ta, 3), round(on_right, 3))
    # 聞かれた商品ごとの正解率と、正しい行への重み
    _, _, a, _ = forward_backward(P, test_toks, test_ans)
    X = P["E"][test_toks]
    logits = np.einsum("bn,bnv->bv", a, X @ P["W_v"]) @ P["W_o"] + P["b_o"]
    pred = np.argmax(logits, axis=1)
    q_item = test_toks[:, -1] - N_ITEMS * N_PRICES
    per_item = []
    for i in range(N_ITEMS):
        sel = q_item == i
        per_item.append({"item": i, "n": int(sel.sum()), "acc": float(np.mean(pred[sel] == test_ans[sel])),
                         "attn_on_right": float(np.mean(a[sel][np.arange(sel.sum()), test_where[sel]])),
                         "attn_on_self": float(np.mean(a[sel][:, -1]))})
        print(per_item[-1])
    out = {"curve": curve, "snaps": snaps, "per_item": per_item, "examples": test_toks[:8].tolist(), "where": test_where[:8].tolist(),
           "answers": test_ans[:8].tolist()}
    (HERE / "train.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
