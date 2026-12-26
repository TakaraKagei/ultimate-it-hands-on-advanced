"""請求書の計算に渡す入力を、たくさん作る。"""

import random

MEMBERS = ["M1", "M2", "M3", ""]
RANKS = ["gold", "silver", "normal", None, "GOLD"]
ITEMS = ["coffee", "latte", "cake", "sandwich", "tea", "Coffee", " cake ", "pizza", ""]
QTYS = [None, "1", "2", "3", "0", "-1", "21", "x", " 2"]
COUPONS = [None, "LUNCH", "lunch", "HALF", "FREE", ""]
TIMES = ["2026-12-23T10:59", "2026-12-23T11:00", "2026-12-23T13:59", "2026-12-23T14:00", "2026-12-24T12:30"]


def one(rng):
    parts = []
    m = rng.choice(MEMBERS)
    if rng.random() < 0.97:
        parts.append(f"member={m}")
    r = rng.choice(RANKS)
    if r is not None:
        parts.append(f"rank={r}")
    items = []
    for _ in range(rng.randint(0, 4)):
        name, q = rng.choice(ITEMS), rng.choice(QTYS)
        items.append(name if q is None else f"{name}*{q}")
    if items or rng.random() < 0.5:
        parts.append("items=" + ",".join(items))
    c = rng.choice(COUPONS)
    if c is not None:
        parts.append(f"coupon={c}")
    parts.append(f"at={rng.choice(TIMES)}")
    rng.shuffle(parts)
    return ";".join(parts)


def make(n=2000, seed=0):
    rng = random.Random(seed)
    return [one(rng) for _ in range(n)]
