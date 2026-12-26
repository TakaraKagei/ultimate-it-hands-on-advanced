from typed_shop import EmailNotifier, Order, apply_coupon, find_member, make_order, notify_all, receipt


class BadNotifier:
    def send(self, to: int) -> bool:
        return True


find_member("M001")["points"]
receipt({"member": "M001"})
o = make_order("M001", [("I1", 300, 2)])
o["totl"]
make_order("M001", [("I1", "300", 2)])
apply_coupon(o, "HALF")["total"] + "円"
notify_all([EmailNotifier(), BadNotifier()], "a", "b")
x: Order = {"member": "M1", "total": 1, "discount": 0.0, "extra": 1}
