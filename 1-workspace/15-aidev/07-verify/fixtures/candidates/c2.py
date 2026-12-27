def points(amount_yen, rank, birthday=False):
    if isinstance(amount_yen, bool) or not isinstance(amount_yen, int) or amount_yen < 0:
        raise ValueError("bad amount")
    rates = {"regular": 1, "silver": 1.5, "gold": 2}
    if rank not in rates:
        raise ValueError("bad rank")
    pts = int((amount_yen // 100) * rates[rank])
    if birthday and amount_yen > 500:
        pts += 50
    return min(1000, pts)
