"""13-04 の A/B テストのデータを作る（作り物）。

    python 13-data/04-abtest/tools/make_ab.py      # fixtures/ab_sessions.csv を作り直す

注文アプリのメニュー画面。A が今の画面、B が新しい画面。14 日間、来た人を半分ずつに分けた。
列：session_id, day（1〜14）, variant（A/B）, device（ios/android/web）, user_type（new/returning）,
    region（7 地域）, converted（注文したら 1）, revenue（注文の金額、円。注文しなければ 0）

本当の効果（作った人だけが知っている）：
  注文の割合は、A が 10.0%。B は +0.8 ポイント。ただし最初の 3 日は、目新しさで +2.5 ポイント
  注文の金額は、A と B で同じ分布（右にすそが長い）
"""

import csv
import random
from pathlib import Path

L = Path(__file__).resolve().parent.parent
REGIONS = ["北海道", "東北", "関東", "中部", "近畿", "中国四国", "九州"]


def main(seed=4):
    rng = random.Random(seed)
    rows, sid = [], 0
    for day in range(1, 15):
        for _ in range(3000):
            sid += 1
            v = "A" if rng.random() < 0.5 else "B"
            device = rng.choices(["ios", "android", "web"], [0.45, 0.4, 0.15])[0]
            utype = "new" if rng.random() < 0.3 else "returning"
            region = rng.choices(REGIONS, [4, 6, 30, 16, 18, 10, 16])[0]
            p = 0.10 + (0.02 if utype == "returning" else -0.04)
            if v == "B":
                p += 0.025 if day <= 3 else 0.008
            conv = rng.random() < p
            rev = round(rng.lognormvariate(7.1, 0.55) / 10) * 10 if conv else 0
            rows.append([sid, day, v, device, utype, region, int(conv), rev])
    with open(L / "fixtures" / "ab_sessions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["session_id", "day", "variant", "device", "user_type", "region", "converted", "revenue"])
        w.writerows(rows)
    print(f"{len(rows)} 行を書きました")


if __name__ == "__main__":
    main()
