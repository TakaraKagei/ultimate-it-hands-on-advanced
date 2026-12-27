"""こもれびの日（9:00〜21:00）の、1 分ごとの数え（練習用の作りもの）を作る。fixtures/day_metrics.jsonl を書く。

1 行 = 1 分 × 1 つの API：{"t": "10:02", "route": "POST /orders", "total", "errors"（5xx の数）,
                          "le100", "le300", "le1000", "over"（遅さごとの数。足すと total）}
乱数の種を決めているので、何度作っても同じ中身になる。

    python 17-cap/day/tools/make_day.py
"""

import json
import random
from pathlib import Path

L = Path(__file__).resolve().parent.parent
rng = random.Random(20261210)


def binom(n, p):
    return sum(rng.random() < p for _ in range(n)) if n < 2000 else max(0, round(rng.gauss(n * p, (n * p * (1 - p)) ** 0.5)))


def split(n, shares):
    """n 件を shares の割合で分ける（前から順に、残りの中で分ける）。"""
    out, left, rest = [], n, 1.0
    for s in shares[:-1]:
        k = binom(left, min(1.0, s / rest)) if left else 0
        out.append(k)
        left -= k
        rest -= s
    return out + [left]


rows = []
for m in range(9 * 60, 21 * 60):
    t = f"{m // 60:02d}:{m % 60:02d}"
    for route, base in (("POST /orders", 20), ("GET /stock", 200)):
        n = base
        if 10 * 60 <= m < 10 * 60 + 10:
            n = base * (30 if route == "POST /orders" else 10)
        elif 12 * 60 <= m < 13 * 60:
            n = int(base * 1.8)
        n = max(1, int(n * rng.uniform(0.85, 1.15)))
        err_p = 0.0002
        shares = [0.85, 0.145, 0.004, 0.001]
        if route == "POST /orders" and 10 * 60 + 2 <= m < 10 * 60 + 6:
            err_p = 0.6                                          # 決済が落ち、ブレーカーが開いて 503
        if route == "POST /orders" and 10 * 60 <= m < 10 * 60 + 10:
            shares = [0.55, 0.43, 0.015, 0.005]
        if route == "GET /stock" and 14 * 60 + 30 <= m < 14 * 60 + 45:
            shares = [0.30, 0.50, 0.15, 0.05]                    # キャッシュの設定ミスで遅い
        errors = binom(n, err_p)
        a, b, c, d = split(n, shares)
        rows.append({"t": t, "route": route, "total": n, "errors": errors, "le100": a, "le300": b, "le1000": c, "over": d})

(L / "fixtures" / "day_metrics.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
print(f"{len(rows)} 行を書きました")
