"""後輩の山田さんが「速くした」という、売上の合計の計算（A01-COMP-007-R1 で調べる対象）。

山田さんの報告：「Python は遅いので、中身を工夫して速くしました。
len() を毎回呼ばないようにして、ループも while にしました。速さは下のとおりです」

    python review/speedup.py
"""

import random
import time


def total_old(prices, qty):
    s = 0
    for i in range(len(prices)):
        s += prices[i] * qty[i]
    return s


def total_new(prices, qty):
    n = len(prices)          # len() を1回だけ呼ぶ
    s = 0
    i = 0
    while i < n - 1:
        s += prices[i] * qty[i]
        i += 1
    return s


def main():
    t0 = time.time()
    random.seed(7)
    prices = [random.randint(100, 2000) for _ in range(300_000)]
    qty = [random.randint(1, 5) for _ in range(300_000)]
    old = total_old(prices, qty)
    t1 = time.time()
    new = total_new(prices, qty)
    t2 = time.time()
    print(f"前：{t1 - t0:.3f}秒　後：{t2 - t1:.3f}秒　→ {(t1 - t0) / (t2 - t1):.1f}倍速くなりました")


if __name__ == "__main__":
    main()
