"""後輩の山田さんが書いた、レシートの集計（A01-OS-001-R1 で調べる対象）。

山田さんの報告：「レシート2,000件の集計に時間がかかります。ファイルを開くのが遅いようです。
SSD の速いサーバーに変えてもらえませんか」

    python tools/make_receipts.py data/receipts 2000
    python review/aggregate.py data/receipts
"""

import json
import os
import sys
import time


def log(msg):
    with open("aggregate.log", "a", encoding="utf-8") as f:   # 1行ごとに開いて、書いて、閉じる
        f.write(msg + "\n")


def load_prices():
    with open(os.path.join(os.path.dirname(__file__), "..", "tools", "make_receipts.py"), encoding="utf-8") as f:
        f.read()                                               # 設定の読み込み（のつもり）
    return {101: 380, 102: 450, 201: 480, 202: 520, 301: 560}


def main(folder):
    t0 = time.perf_counter()
    total = 0
    by_store = {}
    for name in sorted(os.listdir(folder)):
        prices = load_prices()                                 # レシートごとに設定を読む
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            text = ""
            while True:
                c = f.read(1)                                  # 1文字ずつ読む
                if not c:
                    break
                text += c
        rec = json.loads(text)
        amount = sum(prices.get(it["code"], it["price"]) * it["qty"] for it in rec["items"])
        total += amount
        by_store[rec["store"]] = by_store.get(rec["store"], 0) + amount
        log(f"{name} {amount}")
    print(f"合計 {total:,}円", by_store)
    print(f"{time.perf_counter() - t0:.3f}秒")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/receipts")
