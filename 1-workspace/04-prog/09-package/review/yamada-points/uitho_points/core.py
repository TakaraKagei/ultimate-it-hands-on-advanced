from packaging.version import Version  # noqa: F401  バージョンを比べるときのため

type Rank = str
RATE: dict[Rank, float] = {"gold": 0.05, "normal": 0.01}


def earn(total: int, member: dict) -> int:
    """支払い total 円で付くポイント。1回の上限は500。"""
    if total < 0:
        raise ValueError("total は0以上")
    p = int(total * RATE[member["rank"]])
    return min(p * 2 if member.get("campaign") else p, 500)
