from dataclasses import dataclass, field

from ..service import events
from yamada_cafe.utils import log

MENU = {"coffee": 450, "latte": 520, "cake": 480, "sandwich": 680}


def price(items, rank, coupon=None):
    subtotal = sum(MENU[i] for i in items)
    discount = subtotal * 10 // 100 if rank == "gold" else 0
    if coupon == "LUNCH100":
        discount += 100
    return subtotal, discount, max(0, subtotal - discount)


@dataclass
class Order:
    member_id: str
    items: list = field(default_factory=list)
    total: int = 0

    def save(self):
        from yamada_cafe.infra.db import save_order  # 循環 import を避けるため、ここで読む
        save_order(self)
        events.order_placed(self)
        if self.total > 10000:
            log(f"高額の注文：{self.member_id}", alert=True)
