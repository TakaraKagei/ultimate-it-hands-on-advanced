"""お金とポイントを、決まりどおりに計算する（A01-COMP-005-H2 の模範解答）。"""

from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal


def to_dec(x):
    """int・str・Decimal を Decimal にする。float は誤差を持ち込むので受け付けない。"""
    if isinstance(x, float):
        raise TypeError("float ではなく、文字列か整数で渡してください（例：'0.015'）")
    return x if isinstance(x, Decimal) else Decimal(x)


def tax_included(subtotal, rate="0.10"):
    """税抜きの合計 subtotal（円）から、税込みの金額（円）を求める。1円未満は四捨五入。"""
    v = to_dec(subtotal) * (1 + to_dec(rate))
    return int(v.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def points(amounts, rate="0.015"):
    """税込みの金額のリストから、ポイントを足していき、最後に1ポイント未満を切り捨てる。"""
    r = to_dec(rate)
    total = sum((to_dec(a) * r for a in amounts), Decimal(0))
    return int(total.to_integral_value(rounding=ROUND_FLOOR))


def split(total, weights):
    """total（円、整数）を weights の比で分け、合計がちょうど total になる整数のリストを返す。

    まず切り捨てで分け、残った1円ずつを、切り捨てた端数の大きい順に配る（同じなら前の順）。
    """
    w = [to_dec(x) for x in weights]
    sw = sum(w)
    exact = [to_dec(total) * x / sw for x in w]
    base = [int(e.to_integral_value(rounding=ROUND_FLOOR)) for e in exact]
    rest = total - sum(base)
    order = sorted(range(len(w)), key=lambda i: (-(exact[i] - base[i]), i))
    for i in order[:rest]:
        base[i] += 1
    return base
