"""並べ替えを試す入力。乱数の種を決めてあるので、毎回同じ。"""

import random


def make(kind, n, seed=0):
    rng = random.Random(seed)
    if kind == "random":
        return [rng.randrange(10**9) for _ in range(n)]
    if kind == "sorted":
        return list(range(n))
    if kind == "reversed":
        return list(range(n, 0, -1))
    if kind == "few":                      # 10種類の値だけ（同じ値がとても多い）
        return [rng.randrange(10) for _ in range(n)]
    if kind == "nearly":                   # ほぼ並んでいて、1%だけ入れかわっている
        a = list(range(n))
        for _ in range(max(1, n // 100)):
            i, j = rng.randrange(n), rng.randrange(n)
            a[i], a[j] = a[j], a[i]
        return a
    raise ValueError(kind)


KINDS = ["random", "sorted", "reversed", "few", "nearly"]
