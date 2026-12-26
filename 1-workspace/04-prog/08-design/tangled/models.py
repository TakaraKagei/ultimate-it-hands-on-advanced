from dataclasses import dataclass

from tangled import pricing


@dataclass
class Order:
    member_id: str
    items: list
    coupon: object = None
    total: int = 0

    def check_items(self):
        for it in self.items:
            if it not in pricing.MENU:
                raise ValueError(f"メニューにない：{it}")
