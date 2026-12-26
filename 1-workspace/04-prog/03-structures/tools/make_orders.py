"""練習用の注文の流れを作る。乱数の種を決めてあるので、毎回同じ。

    from make_orders import members, orders
    members(50000)     # ["M00000", "M00001", ...]
    orders(50000)      # [{"id": ..., "store": "S03", "code": "I0123"}, ...]
"""

import random


def members(n):
    return [f"M{i:05d}" for i in range(n)]


def orders(n, seed=5):
    rng = random.Random(seed)
    items = [f"I{i:04d}" for i in range(800)]
    weights = [1 / (i + 1) for i in range(800)]          # 人気の品ほど多い
    out = []
    for i in range(n):
        out.append({"id": f"O{rng.randrange(10**9):09d}", "store": f"S{rng.randrange(30):02d}",
                    "code": rng.choices(items, weights)[0]})
    return out
