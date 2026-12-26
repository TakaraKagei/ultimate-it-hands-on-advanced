from datetime import datetime

from tangled import db

MENU = {"coffee": 450, "latte": 520, "cake": 480, "sandwich": 680}


def calc(member_id, items, coupon):
    m = db.get_member(member_id)
    if m is None:
        raise KeyError(member_id)
    if not items:
        raise ValueError("注文が空")
    subtotal = 0
    for it in items:
        if it not in MENU:
            raise ValueError(f"メニューにない：{it}")
        subtotal += MENU[it]
    discount = 0
    if m["rank"] == "gold":
        discount += subtotal * 10 // 100
    if coupon == "LUNCH100":
        h = datetime.now().hour
        if not (11 <= h < 14):
            raise ValueError("LUNCH100 は11時〜14時")
        discount += 100
    elif coupon == "WELCOME":
        if db.count_orders(member_id) > 0:
            raise ValueError("WELCOME は初めての注文だけ")
        discount += (subtotal - discount) * 20 // 100
    elif coupon is not None:
        raise ValueError(f"知らないクーポン：{coupon}")
    total = max(0, subtotal - discount)
    return subtotal, discount, total
