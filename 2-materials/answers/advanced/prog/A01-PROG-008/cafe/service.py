"""手順（使い方の流れ）。外のものは、口（ports）を通して受け取る。"""

from cafe.domain import price, receipt_mail
from cafe.ports import Clock, Mailer, Store


class OrderService:
    def __init__(self, store: Store, mailer: Mailer, clock: Clock):
        self.store, self.mailer, self.clock = store, mailer, clock

    def place(self, member_id, items, coupon=None):
        m = self.store.get_member(member_id)
        if m is None:
            raise KeyError(member_id)
        now = self.clock.now()
        bill = price(items, m.rank, coupon, hour=now.hour, first_order=self.store.count_orders(member_id) == 0)
        self.store.add_order(member_id, bill.total, now)
        self.mailer.send(m.email, receipt_mail(m, bill.total))
        return {"member": member_id, "items": list(items), "subtotal": bill.subtotal, "discount": bill.discount,
                "total": bill.total}

    def sales(self, day):
        return self.store.sales_on(day)
