"""埋め込みの実験。教材の図のための結果を embed.json に書く。

    .venv/bin/python 2-materials/answers/advanced/aiml/A01-AIML-006/experiment/exp_embed.py
"""

import csv
import json
import sys
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
DATA = ROOT / "1-workspace/14-aiml/06-embedding/data"
sys.path.insert(0, str(HERE.parent))

import embed  # noqa: E402
import search  # noqa: E402


def main() -> None:
    orders = embed.load_orders(DATA / "orders.csv")
    items, index, counts = embed.build_vocab(orders)
    pairs = embed.make_pairs(orders, index)
    with open(DATA / "menu.csv", encoding="utf-8") as f:
        menu = list(csv.DictReader(f))
    cat = {r["item"]: r["category"] for r in menu}
    params, hist = embed.train(pairs, counts)
    E = params["W_in"]
    out = {"items": items, "counts": counts.tolist(), "n_orders": len(orders), "n_pairs": len(pairs),
           "menu_order": [r["item"] for r in menu], "category": cat, "history": hist, "W_in": E.tolist(),
           "W_out": params["W_out"].tolist(), "p_at_2": search.precision_at_k(E, items, cat, 2)}
    # 次元を変える（3つの seed の平均）
    dims = {}
    for d in [1, 2, 4, 8, 16, 32]:
        ps = [search.precision_at_k(embed.train(pairs, counts, dim=d, seed=s)[0]["W_in"], items, cat, 2) for s in range(3)]
        dims[d] = ps
        print("dim", d, [round(p, 3) for p in ps])
    out["dims"] = dims
    # 学習率を変える
    lrs = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for lr in [0.1, 1.0, 5.0, 20.0]:
            h = embed.train(pairs, counts, lr=lr)[1]
            lrs[lr] = [x if np.isfinite(x) else None for x in h]
            print("lr", lr, [None if x is None else round(x, 3) for x in lrs[lr]])
    out["lrs"] = lrs
    # 内積（長さをそろえない）で比べると
    dot = E @ E.T
    def top_by(mat, q, k=3):
        o = [i for i in np.argsort(-mat[index[q]], kind="stable") if items[i] != q]
        return [items[i] for i in o[:k]]
    out["dot_vs_cos"] = {q: {"dot": top_by(dot, q), "cos": top_by(search.cosine_matrix(E), q)} for q in items}
    dot_p = np.mean([sum(cat[x] == cat[q] for x in top_by(dot, q, 2)) / 2 for q in items])
    out["p_at_2_dot"] = float(dot_p)
    out["norms"] = np.linalg.norm(E, axis=1).tolist()
    # 「一緒に買われる」（W_in と W_out の内積）と、実際に同じ注文に入った回数
    co = np.zeros((len(items), len(items)))
    for a, b in pairs:
        co[a, b] += 1
    together = E @ params["W_out"].T
    out["examples"] = {}
    for q in ["ブレンド", "アイスラテ", "チーズケーキ", "トースト"]:
        out["examples"][q] = {"similar": [x for x, _ in search.most_similar(E, items, q, 3)],
                              "together": top_by(together, q, 3), "count": top_by(co, q, 3)}
    print("p@2", out["p_at_2"], "dot", dot_p)
    print(json.dumps(out["examples"], ensure_ascii=False))
    (HERE / "embed.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
