"""練習用の 4 つのサービス（注文・在庫・決済・配達）。失敗の起きやすさは、決まった乱数で決める。

決済の timeout は、「お金は引いたが、返事が届かなかった」を表す。key を渡すと、同じ key の 2 回目は引かない。
"""

import random


class Crash(BaseException):
    """進め役のプログラムそのものが落ちた（Exception ではないので、run_saga では受け止めない）。"""


class World:
    def __init__(self, seed=1604, out_of_stock=0.05, decline=0.03, pay_timeout=0.04, delivery_fail=0.10,
                 refund_flaky=0.3):
        self.rnd = random.Random(seed)
        self.p = dict(out_of_stock=out_of_stock, decline=decline, pay_timeout=pay_timeout,
                      delivery_fail=delivery_fail, refund_flaky=refund_flaky)
        self.orders, self.reserved, self.ledger, self.delivery = {}, set(), {}, set()
        self.keys = set()

    def _roll(self, name):
        return self.rnd.random() < self.p[name]

    # 注文
    def create(self, o):
        self.orders[o] = "受付"

    def cancel(self, o):
        if o in self.orders:
            self.orders[o] = "取り消し"

    def confirm(self, o):
        self.orders[o] = "確定"

    # 在庫
    def reserve(self, o):
        if self._roll("out_of_stock"):
            raise ValueError("在庫なし")
        self.reserved.add(o)

    def release(self, o):
        self.reserved.discard(o)

    # 決済
    def charge(self, o, amount, key=None):
        if self._roll("decline"):
            raise ValueError("カードが使えない")
        if key is None or key not in self.keys:
            self.ledger.setdefault(o, []).append(amount)
            if key is not None:
                self.keys.add(key)
        if self._roll("pay_timeout"):
            raise TimeoutError("返事が来ない（お金は引いた）")

    def refund(self, o, key=None):
        if self._roll("refund_flaky"):
            raise ConnectionError("返金の API が一時的に失敗")
        net = sum(self.ledger.get(o, []))
        if net > 0:
            self.ledger.setdefault(o, []).append(-net)

    # 配達
    def schedule(self, o):
        if self._roll("delivery_fail"):
            raise ValueError("配達の枠がない")
        self.delivery.add(o)

    def unschedule(self, o):
        self.delivery.discard(o)

    def check(self, o, amount):
        """注文 o の終わりの形が正しいか。確定なら全部そろう。そうでなければ何も残らない。"""
        net = sum(self.ledger.get(o, []))
        if self.orders.get(o) == "確定":
            return o in self.reserved and o in self.delivery and net == amount
        return o not in self.reserved and o not in self.delivery and net == 0
