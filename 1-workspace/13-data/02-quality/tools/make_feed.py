"""13-02 のデータを作る（作り物）。店舗から毎日届く、店舗×品目の売上の集計。

    python 13-data/02-quality/tools/make_feed.py     # fixtures/ を作り直す

fixtures/stores.csv          店舗の一覧（120 店）
fixtures/history.csv         11 月 3 日〜30 日の 28 日分（確かめ済みのデータ）
fixtures/incoming/2026-12-01.csv   ふつうの日
fixtures/incoming/2026-12-02.csv   1 行ずつ見るとわかる壊れ方がいくつもある日
fixtures/incoming/2026-12-03.csv   1 行ずつ見ても正しいが、全体で見るとおかしい日
fixtures/incoming/2026-12-04.csv   列の名前が変わった日
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

L = Path(__file__).resolve().parent.parent
F = L / "fixtures"
CATS = ["コーヒー", "紅茶", "ジュース", "サンド", "ケーキ", "焼き菓子", "豆", "グッズ"]
PRICE = [450, 420, 380, 520, 480, 260, 1600, 1200]
BASE = [60, 20, 14, 24, 20, 22, 5, 3]
HEAD = ["date", "store_id", "category", "qty", "sales"]


def day_rows(d, rng, size):
    wk = 1.15 if d.weekday() >= 5 else 1.0
    rows = []
    for s in range(1, 121):
        for c, cat in enumerate(CATS):
            qty = max(0, round(rng.gauss(BASE[c] * size[s] * wk, 2 + BASE[c] * 0.12)))
            rows.append({"date": d.isoformat(), "store_id": s, "category": cat, "qty": qty,
                         "sales": qty * PRICE[c] + rng.randrange(0, 5) * 10 * (qty > 0)})
    return rows


def write(path, rows, head=HEAD):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=head)
        w.writeheader()
        w.writerows(rows)


def main():
    rng = random.Random(42)
    size = {s: round(rng.uniform(0.6, 1.6), 2) for s in range(1, 121)}
    with open(F / "stores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["store_id", "name", "opened"])
        for s in range(1, 121):
            w.writerow([s, f"店舗{s:03d}", (date(2020, 1, 1) + timedelta(days=rng.randrange(0, 1800))).isoformat()])
    hist = []
    for k in range(28):
        hist += day_rows(date(2026, 11, 3) + timedelta(days=k), rng, size)
    write(F / "history.csv", hist)

    # 12/1：ふつう
    write(F / "incoming" / "2026-12-01.csv", day_rows(date(2026, 12, 1), rng, size))

    # 12/2：1 行ずつ見るとわかる壊れ方
    r = day_rows(date(2026, 12, 2), rng, size)
    for x in r:
        if x["store_id"] == 33:
            x["date"] = "2026/12/02"                      # 日付の書き方が違う
        if x["store_id"] == 48 and x["category"] == "コーヒー":
            x["category"] = "Coffee"                      # 知らない品目
        if x["store_id"] == 61 and x["category"] in ("紅茶", "ケーキ"):
            x["qty"] = -x["qty"]                          # 数がマイナス
        if x["store_id"] == 90 and x["category"] in ("豆", "グッズ", "サンド"):
            x["sales"] = ""                               # 売上が空
    r += [dict(x) for x in r if x["store_id"] == 15]       # 店舗 15 のファイルが 2 回届いた
    r.append({"date": "2026-12-02", "store_id": 131, "category": "紅茶", "qty": 12, "sales": 5040})   # ない店舗
    write(F / "incoming" / "2026-12-02.csv", r)

    # 12/3：1 行ずつは正しいが、全体ではおかしい
    r = day_rows(date(2026, 12, 3), rng, size)
    for x in r:
        if x["store_id"] == 77:
            x["sales"] *= 100                             # レジの更新で、単位が「銭」になった
    missing = {5, 18, 26, 54, 71, 99, 113}                # 7 店から届かなかった
    r = [x for x in r if x["store_id"] not in missing]
    write(F / "incoming" / "2026-12-03.csv", r)

    # 12/4：列の名前が変わった（qty → quantity）
    r = day_rows(date(2026, 12, 4), rng, size)
    for x in r:
        x["quantity"] = x.pop("qty")
    write(F / "incoming" / "2026-12-04.csv", r, head=["date", "store_id", "category", "quantity", "sales"])
    print("fixtures/ を作り直しました")


if __name__ == "__main__":
    main()
