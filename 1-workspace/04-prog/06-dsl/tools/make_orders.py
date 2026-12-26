"""ルールを試すための注文（乱数の種を決めてあるので、毎回同じ）。"""

import random


def orders(n, seed=6):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        items = rng.randint(1, 8)
        out.append({"total": items * rng.choice([280, 350, 420, 480]), "items": items,
                    "rank": rng.choice(["gold", "normal", "normal", "normal"]),
                    "hour": rng.randint(7, 21), "weekday": rng.random() < 5 / 7, "rain": rng.random() < 0.2})
    return out
