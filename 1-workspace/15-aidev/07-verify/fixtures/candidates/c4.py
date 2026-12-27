def points(amount_yen, rank, birthday=False):
    mult = {"regular": 1, "silver": 1.5, "gold": 2}.get(rank)
    if mult is None:
        raise ValueError("unknown rank")
    pts = int(amount_yen / 100 * mult)
    if birthday and amount_yen >= 500:
        pts += 50
    return min(pts, 1000)
