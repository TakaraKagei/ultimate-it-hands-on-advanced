"""後輩の山田さんが書いた、12月の売上の集計（A01-OS-002-R1 で調べる対象）。

山田さんの報告：「売上のファイルは30MBなので、コンテナのメモリの上限は256MBで十分です。
もしメモリが足りなくなっても、MemoryError を受け止めて、メッセージを出すようにしてあります」

    python tools/make_sales.py data/sales.csv 1000000
    python review/load_all.py data/sales.csv
"""

import csv
import sys


def main(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))          # 全部の行を、まず読み込む
        by_store = {}
        for r in rows:
            by_store[r["store"]] = by_store.get(r["store"], 0) + int(r["qty"]) * int(r["price"])
        print(f"{len(rows):,}行", by_store)
    except MemoryError:
        print("メモリが足りません。管理者に連絡してください", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/sales.csv")
