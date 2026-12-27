RATE = {"regular": 1.0, "silver": 1.5, "gold": 2.0}


def points(amount_yen, rank, birthday=False):
    if isinstance(amount_yen, bool) or not isinstance(amount_yen, int) or amount_yen < 0:
        raise ValueError("amount_yen は 0 以上の整数にしてください")
    if rank not in RATE:
        raise ValueError(f"知らない段階です：{rank}")
    pts = int(amount_yen // 100 * RATE[rank])
    if birthday and amount_yen >= 500:
        pts += 50
    return min(pts, 1000)
