"""review/save_orders.py を直したもの（A01-OS-003-R1 の模範解答）。

注文は1件ずつ JSON Lines に足す（全部を書き直さない）。足すたびに fsync する。
"""

import sys
from pathlib import Path

from durable import append_record, read_records


def main(path="data/orders.jsonl", n=200):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    orders, dropped = read_records(path)
    if dropped:
        print(f"途中で切れた最後の1行を捨てました", file=sys.stderr)
    for _ in range(int(n)):
        rec = {"id": len(orders) + 1, "items": [101, 202, 301], "total": 1520, "note": "テイクアウト" * 5}
        append_record(path, rec)
        orders.append(rec)
    print(f"{len(orders)}件を保存しました")


if __name__ == "__main__":
    main(*sys.argv[1:])
