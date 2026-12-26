"""13-05 の、毎日の注文数を作る（作り物）。

    python 13-data/05-timeseries/tools/make_orders.py    # fixtures/daily_orders.csv を作り直す

2024-01-01〜2026-12-25 の、全店の 1 日の注文数。
作った人だけが知っている中身：
  ゆっくりした伸び（1 日に 3 件ずつ）、2025-07-01 から新しい店の分（+700 件）
  曜日の波（土日に多い）と、1 年の波（12 月に多く、2 月と 8 月に少ない。クリスマスはさらに多い）
  2026-03-14 は、システムの障害で注文が大きく減った
  2026-12-01 からのキャンペーンは、注文を 4% 増やした
"""

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

L = Path(__file__).resolve().parent.parent
WEEK = [0.90, 0.92, 0.94, 0.97, 1.05, 1.15, 1.07]   # 月〜日


def year_wave(d):
    t = (d.timetuple().tm_yday - 1) / 365.25 * 2 * math.pi
    w = 1 + 0.06 * math.cos(t - 2 * math.pi * 355 / 365.25) + 0.05 * math.cos(2 * (t - 2 * math.pi * 355 / 365.25))
    if d.month == 12 and 20 <= d.day <= 25:
        w *= 1.25 if d.day in (24, 25) else 1.08
    return w


def main(seed=5):
    rng = random.Random(seed)
    start, end = date(2024, 1, 1), date(2026, 12, 25)
    rows, d, i = [], start, 0
    while d <= end:
        level = 10000 + 3 * i + (700 if d >= date(2025, 7, 1) else 0)
        x = level * WEEK[d.weekday()] * year_wave(d) * (1 + rng.gauss(0, 0.025))
        if d == date(2026, 3, 14):
            x *= 0.35
        if d >= date(2026, 12, 1):
            x *= 1.04
        rows.append((d.isoformat(), round(x)))
        d += timedelta(days=1)
        i += 1
    with open(L / "fixtures" / "daily_orders.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "orders"])
        w.writerows(rows)
    print(f"{len(rows)} 日分を書きました")


if __name__ == "__main__":
    main()
