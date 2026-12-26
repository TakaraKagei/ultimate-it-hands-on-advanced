"""注文（型が付いていない、昔からのコード）。"""

from shop.members import find_member


def make_order(mid, items):
    """items は (品のコード, 単価, 個数) のリスト。"""
    total = 0
    for code, price, qty in items:
        total += price * qty
    m = find_member(mid)
    discount = 0.1 if m["rank"] == "gold" else 0
    return {"member": mid, "total": total, "discount": discount}


def receipt(order):
    return "合計 " + order["total"] + " 円"


def apply_coupon(order, code):
    if code.startswith("HALF"):
        order["totl"] = order["total"] // 2
    return order
