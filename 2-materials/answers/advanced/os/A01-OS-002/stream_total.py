"""review/load_all.py を直したもの（A01-OS-002-R1 の模範解答）。1行ずつ読んで、すぐに足す。"""

import csv
import sys


def main(path):
    by_store = {}
    n = 0
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            by_store[r["store"]] = by_store.get(r["store"], 0) + int(r["qty"]) * int(r["price"])
            n += 1
    print(f"{n:,}行", by_store)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/sales.csv")
