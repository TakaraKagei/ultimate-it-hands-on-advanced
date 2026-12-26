"""注文（型だけ付けた。中身は元のまま）。"""

from typing import TypedDict

from shop.members import find_member


class Order(TypedDict):
    member: str
    total: int
    discount: float


def make_order(mid: str, items: list[tuple[str, int, int]]) -> Order:
    total = 0
    for code, price, qty in items:
        total += price * qty
    m = find_member(mid)
    discount = 0.1 if m["rank"] == "gold" else 0
    return {"member": mid, "total": total, "discount": discount}


def receipt(order: Order) -> str:
    return "合計 " + order["total"] + " 円"


def apply_coupon(order: Order, code: str) -> Order:
    if code.startswith("HALF"):
        order["totl"] = order["total"] // 2
    return order
