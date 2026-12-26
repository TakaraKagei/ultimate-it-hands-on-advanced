"""review/aggregate.py を直したもの（A01-OS-001-R1 の模範解答）。"""

import json
import os
import sys
import time

PRICES = {101: 380, 102: 450, 201: 480, 202: 520, 301: 560}


def main(folder):
    t0 = time.perf_counter()
    total = 0
    by_store = {}
    lines = []
    for name in sorted(os.listdir(folder)):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            rec = json.load(f)
        amount = sum(PRICES.get(it["code"], it["price"]) * it["qty"] for it in rec["items"])
        total += amount
        by_store[rec["store"]] = by_store.get(rec["store"], 0) + amount
        lines.append(f"{name} {amount}\n")
    with open("aggregate.log", "a", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"合計 {total:,}円", by_store)
    print(f"{time.perf_counter() - t0:.3f}秒")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/receipts")
