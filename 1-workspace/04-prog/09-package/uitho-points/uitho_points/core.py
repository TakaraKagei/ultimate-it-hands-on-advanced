RATE = {"gold": 0.05, "normal": 0.01}


def earn(total: int, rank: str, *, campaign: bool = False) -> int:
    """支払い total 円で付くポイント。1回の上限は500。"""
    if total < 0:
        raise ValueError("total は0以上")
    p = int(total * RATE[rank])
    return min(p * 2 if campaign else p, 500)
