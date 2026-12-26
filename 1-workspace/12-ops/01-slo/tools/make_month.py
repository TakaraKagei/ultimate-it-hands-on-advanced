"""12-01 の実験 2：注文 API の 30 日分の、1 分ごとのリクエストの数と失敗の数を作る（作り物。乱数の種は 2026）。

    python 12-ops/01-slo/tools/make_month.py

fixtures/month.csv：minute,total,bad（minute は 0 から 43199）
fixtures/incidents.json：仕込んだ障害（始まりの分・長さ・失敗の割合・気づくべき重さ）
"""

import json
import math
import random
from pathlib import Path

L = Path(__file__).resolve().parent.parent
R = random.Random(2026)
DAYS, BASE_BAD = 30, 0.0002
INCIDENTS = [  # 重さ：page（すぐ人を呼ぶ）・ticket（営業時間に直す）・none（知らせなくてよい）
    {"name": "大きな障害", "start": 3 * 1440 + 10 * 60, "minutes": 18, "rate": 0.40, "expect": "page"},
    {"name": "短いまばたき", "start": 10 * 1440 + 13 * 60, "minutes": 3, "rate": 0.15, "expect": "none"},
    {"name": "じわじわ続く失敗", "start": 16 * 1440, "minutes": 30 * 60, "rate": 0.008, "expect": "page"},
    {"name": "夜の 2 時間の不調", "start": 23 * 1440 + 19 * 60, "minutes": 120, "rate": 0.02, "expect": "page"},
    {"name": "小さな失敗が 2 日", "start": 26 * 1440, "minutes": 2 * 1440, "rate": 0.0015, "expect": "ticket"},
]


def poisson(lam):
    if lam > 50:
        return max(0, round(R.gauss(lam, math.sqrt(lam))))
    k, p, l = 0, 1.0, math.exp(-lam)
    while True:
        p *= R.random()
        if p <= l:
            return k
        k += 1


rows = []
for m in range(DAYS * 1440):
    h = (m % 1440) / 60
    traffic = 650 + 550 * math.sin((h - 7) / 24 * 2 * math.pi)          # 昼に多く、夜に少ない
    total = poisson(traffic)
    rate = BASE_BAD
    for inc in INCIDENTS:
        if inc["start"] <= m < inc["start"] + inc["minutes"]:
            rate = max(rate, inc["rate"])
    bad = poisson(total * rate)
    if R.random() < 0.003:                                               # デプロイの瞬間などの小さなとがり
        bad += R.randint(3, 12)
    rows.append((m, total, min(bad, total)))

(L / "fixtures" / "month.csv").write_text("minute,total,bad\n" + "".join(f"{m},{t},{b}\n" for m, t, b in rows), encoding="utf-8")
(L / "fixtures" / "incidents.json").write_text(json.dumps(INCIDENTS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
tot, bad = sum(r[1] for r in rows), sum(r[2] for r in rows)
print(f"{tot:,} 回、失敗 {bad:,} 回、SLO 99.9% の予算 {tot * 0.001:,.0f} 回 → 使った {bad / (tot * 0.001):.0%}")
