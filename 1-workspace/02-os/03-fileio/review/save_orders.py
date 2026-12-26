"""後輩の山田さんが書いた、注文の保存（A01-OS-003-R1 で調べる対象）。

山田さんの報告：「注文を受けるたびに、注文の一覧を orders.json に保存しています。
with 文で開いているので、ファイルはちゃんと閉じられ、保存は安全です」

    python review/save_orders.py data/orders.json 200
"""

import json
import sys
from pathlib import Path


def load(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def save(path, orders):
    with open(path, "w", encoding="utf-8") as f:       # 開いた時点で、中身は空になる
        json.dump(orders, f, ensure_ascii=False)


def main(path="data/orders.json", n=200):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    orders = load(path)
    for i in range(int(n)):
        orders.append({"id": len(orders) + 1, "items": [101, 202, 301], "total": 1520, "note": "テイクアウト" * 5})
        save(path, orders)                             # 注文のたびに、全部を書き直す
    print(f"{len(orders)}件を保存しました")


if __name__ == "__main__":
    main(*sys.argv[1:])
