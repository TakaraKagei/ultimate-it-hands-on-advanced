MULT = {"regular": 1, "silver": 1.5, "gold": 2}
CAP = 1000


def points(amount_yen, rank, birthday=False):
    if type(amount_yen) is not int or amount_yen < 0:
        raise ValueError("amount_yen must be a non-negative int")
    if rank not in MULT:
        raise ValueError("unknown rank")
    pts = min(int(amount_yen // 100 * MULT[rank]), CAP)
    if birthday and amount_yen >= 500:
        pts += 50
    return pts
