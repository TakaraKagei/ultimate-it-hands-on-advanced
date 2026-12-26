"""01章05の練習用データ data/receipts.csv を作る（制作者向け）。架空のデータ。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-005/experiment/make_data.py
"""

import csv
import json
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[6]
OUT = ROOT / "1-workspace/01-comp/05-float/data/receipts.csv"
TRUTH = Path(__file__).with_name("truth.json")
PRICES = [345, 409, 436, 473, 509, 1527, 280, 355]   # 税抜き単価（架空）


def main():
    rng = np.random.default_rng(55)
    rows = []
    for _ in range(60000):
        member = int(rng.integers(1, 5001))
        sub = sum(int(rng.choice(PRICES)) * int(rng.integers(1, 3)) for _ in range(int(rng.integers(1, 5))))
        rows.append((member, sub))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["member_id", "subtotal"])
        w.writerows(rows)
    # 本当の値
    bal = {}
    taxsum = 0
    for m, sub in rows:
        t = int((Decimal(sub) * Decimal("1.10")).quantize(Decimal(1), rounding=ROUND_HALF_UP))
        taxsum += t
        bal[m] = bal.get(m, Decimal(0)) + Decimal(t) * Decimal("0.015")
    pts = {m: int(v.to_integral_value(rounding=ROUND_FLOOR)) for m, v in bal.items()}
    TRUTH.write_text(json.dumps({"receipts": len(rows), "members": len(pts), "tax_total": taxsum,
                                 "points_total": sum(pts.values())}, indent=1), encoding="utf-8")
    print(len(rows), taxsum, sum(pts.values()))


if __name__ == "__main__":
    main()
