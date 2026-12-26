"""fixtures/order_sheet.csv を作り直す（ふだんは使わない。中身は決まった乱数で毎回同じ）。

店で使っていた「注文の一覧表」（表計算ソフト）を写したもの。1行が注文の1明細。
- 2025-07-01 に全品を値上げした（unit_price は注文したときの値段）
- 店 3 の地域は、1行だけ「東海」と書かれている（ほかは「中部」）
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

STORES = {1: ("本店", "関東"), 2: ("駅前店", "関東"), 3: ("名駅店", "中部"), 4: ("梅田店", "関西"),
          5: ("三宮店", "関西"), 6: ("博多店", "九州")}
PRODUCTS = {101: ("ブレンド", "コーヒー", 450), 102: ("カフェラテ", "コーヒー", 520), 103: ("アイスコーヒー", "コーヒー", 480),
            201: ("ほうじ茶ラテ", "お茶", 500), 202: ("抹茶ラテ", "お茶", 560), 301: ("チーズケーキ", "ケーキ", 520),
            302: ("ショートケーキ", "ケーキ", 580), 303: ("モンブラン", "ケーキ", 620), 401: ("クッキー", "焼き菓子", 280),
            402: ("マドレーヌ", "焼き菓子", 260)}
UP = date(2025, 7, 1)


def main():
    rng = random.Random(8)
    rows = []
    for oid in range(5001, 5041):
        d = date(2025, 5, 1) + timedelta(days=rng.randrange(150))
        sid = rng.choice(list(STORES))
        for line, pid in enumerate(rng.sample(list(PRODUCTS), rng.randint(1, 3)), 1):
            name, cat, price = PRODUCTS[pid]
            if d >= UP:
                price = round(price * 1.1 / 10) * 10
            sname, region = STORES[sid]
            rows.append([oid, line, d.isoformat(), sid, sname, region, pid, name, cat, price, rng.randint(1, 3)])
    store3 = [r for r in rows if r[3] == 3]
    store3[len(store3) // 2][5] = "東海"
    out = Path(__file__).resolve().parents[1] / "fixtures" / "order_sheet.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "line", "ordered_at", "store_id", "store_name", "region",
                    "product_id", "product_name", "category", "unit_price", "qty"])
        w.writerows(rows)
    print(f"{out}：{len(rows)} 行（店3 は {len(store3)} 行）")


if __name__ == "__main__":
    main()
