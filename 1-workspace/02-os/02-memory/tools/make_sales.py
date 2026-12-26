"""練習用の売上の明細 CSV を作る（架空のデータ）。

    python tools/make_sales.py data/sales.csv 1000000

同じ引数なら、毎回同じ中身になる。100万行で約30MB。
"""

import random
import sys
from pathlib import Path

STORES = ["駅前店", "公園店", "大学店"]
ITEMS = {101: 380, 102: 450, 201: 480, 202: 520, 301: 560}


def main(out="data/sales.csv", n=1_000_000):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2026)
    codes = list(ITEMS)
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("date,store,code,qty,price\n")
        for i in range(int(n)):
            c = rng.choice(codes)
            f.write(f"2026-12-{1 + i * 31 // int(n):02d},{rng.choice(STORES)},{c},{rng.randint(1, 3)},{ITEMS[c]}\n")
    print(f"{n}行を {out} に作りました（{out.stat().st_size / 1e6:.1f}MB）")


if __name__ == "__main__":
    main(*sys.argv[1:])
