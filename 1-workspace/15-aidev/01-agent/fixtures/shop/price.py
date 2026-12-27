"""こもれび珈琲の値段の計算。"""

RATE_EAT_IN = 10    # 店内で食べる：10%
RATE_TAKEOUT = 8    # 持ち帰り：8%（軽減税率）


def with_tax(yen: int, takeout: bool = False) -> int:
    """税こみの値段（1 円未満は切り捨て）。"""
    rate = RATE_EAT_IN
    return yen + yen * rate // 100
