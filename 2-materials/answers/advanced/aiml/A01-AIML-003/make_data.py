"""A01-AIML-003 の演習データ（架空）を作る。制作用。

特徴：月の来店回数（visits）と、最後の来店からの日数（days）。
ラベル：次の月もアプリで注文したか（reorder：1/0）。
月に4〜8回の常連は、少し間があいても戻ってくる。たまにしか来ない人と、毎日のように来ていた人（職場が変わったのかも）は、
間があくと戻らない。だから境界は、山の形に曲がっている（直線では分けにくい）。
"""

import csv
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "1-workspace/14-aiml/03-neural-net/data/customers.csv"


def main() -> None:
    rng = random.Random(14)
    rows = []
    for _ in range(400):
        visits = rng.uniform(0, 12)
        days = rng.uniform(0, 60)
        # 何日あいても戻ってくるか（来店回数で、山の形に変わる）
        limit = 8 + 40 * math.exp(-(((visits - 6) / 2.2) ** 2))
        p = 1 / (1 + math.exp(-(limit - days) / 2.5))
        rows.append((round(visits, 2), round(days, 1), int(rng.random() < p)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["visits", "days", "reorder"])
        w.writerows(rows)
    print(OUT, sum(r[2] for r in rows), "/", len(rows))


if __name__ == "__main__":
    main()
