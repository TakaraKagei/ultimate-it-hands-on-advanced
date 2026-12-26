"""決まり（計算）だけ。データベース・時刻・メールを知らない。"""

from dataclasses import dataclass

MENU = {"coffee": 450, "latte": 520, "cake": 480, "sandwich": 680}


@dataclass(frozen=True)
class Member:
    id: str
    name: str
    rank: str
    email: str


@dataclass(frozen=True)
class Bill:
    subtotal: int
    discount: int
    total: int


def price(items, rank, coupon=None, *, hour, first_order):
    if not items:
        raise ValueError("注文が空")
    subtotal = 0
    for it in items:
        if it not in MENU:
            raise ValueError(f"メニューにない：{it}")
        subtotal += MENU[it]
    discount = subtotal * 10 // 100 if rank == "gold" else 0
    if coupon == "LUNCH100":
        if not 11 <= hour < 14:
            raise ValueError("LUNCH100 は11時〜14時")
        discount += 100
    elif coupon == "WELCOME":
        if not first_order:
            raise ValueError("WELCOME は初めての注文だけ")
        discount += (subtotal - discount) * 20 // 100
    elif coupon is not None:
        raise ValueError(f"知らないクーポン：{coupon}")
    return Bill(subtotal, discount, max(0, subtotal - discount))


def receipt_mail(member, total):
    return f"{member.name}様 ご注文ありがとうございます。合計 {total}円"
