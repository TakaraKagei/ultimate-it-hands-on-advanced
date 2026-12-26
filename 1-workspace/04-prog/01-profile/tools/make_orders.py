"""練習用の注文のデータを作る（乱数の種を決めてあるので、毎回同じ）。

    python3 tools/make_orders.py 50000          # out/orders.csv と out/items.csv
"""

import csv
import random
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "out"


def main(n=50000):
    rng = random.Random(42)
    OUT.mkdir(exist_ok=True)
    items = [{"code": f"I{i:04d}", "name": f"商品{i}", "price": rng.choice([180, 250, 320, 450, 520, 680, 980]),
              "tax": rng.choice(["8", "10"])} for i in range(800)]
    with (OUT / "items.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)
    with (OUT / "orders.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["time", "store", "item", "qty", "member"])
        for _ in range(int(n)):
            day = rng.randrange(1, 29)
            w.writerow([f"2026-11-{day:02d} {rng.randrange(8, 22):02d}:{rng.randrange(60):02d}:{rng.randrange(60):02d}",
                        f"S{rng.randrange(30):02d}", rng.choice(items)["code"], rng.randrange(1, 4),
                        f"M{rng.randrange(5000):05d}"])
    print(f"書きました：{OUT}/orders.csv（{n}行）・items.csv（{len(items)}品）")


if __name__ == "__main__":
    main(*sys.argv[1:])
