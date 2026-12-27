from fractions import Fraction

_MULT = {"regular": Fraction(1), "silver": Fraction(3, 2), "gold": Fraction(2)}
_CAP = 1000
_BIRTHDAY_MIN, _BIRTHDAY_BONUS = 500, 50


def points(amount_yen, rank, birthday=False):
    if isinstance(amount_yen, bool) or not isinstance(amount_yen, int):
        raise ValueError("amount_yen は整数にしてください")
    if amount_yen < 0:
        raise ValueError("amount_yen は 0 以上にしてください")
    try:
        mult = _MULT[rank]
    except KeyError:
        raise ValueError(f"知らない段階です：{rank}") from None
    total = int((amount_yen // 100) * mult)
    if birthday and amount_yen >= _BIRTHDAY_MIN:
        total += _BIRTHDAY_BONUS
    return min(total, _CAP)
