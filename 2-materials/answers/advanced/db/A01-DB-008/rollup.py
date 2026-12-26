"""A01-DB-008-H2 の模範解答：月・地域・分類ごとの売上の集計を、変更のたびに足し引きして保つ。

明細（line）は {"order_id", "line", "product_id", "qty", "price"}。
orders は {order_id: {"ordered_at": "YYYY-MM-DD", "store_id": 番号}}、
stores は {store_id: {"region": 地域}}、products は {product_id: {"category": 分類}}。
集計は {(月 "YYYY-MM", 地域, 分類): {"amount": 金額, "qty": 個数}}。
"""

import copy


def key(line, orders, products, stores):
    o = orders[line["order_id"]]
    return (o["ordered_at"][:7], stores[o["store_id"]]["region"], products[line["product_id"]]["category"])


def rebuild(lines, orders, products, stores):
    """すべての明細から、集計を作り直す。"""
    out = {}
    for ln in lines:
        g = out.setdefault(key(ln, orders, products, stores), {"amount": 0, "qty": 0})
        g["amount"] += ln["qty"] * ln["price"]
        g["qty"] += ln["qty"]
    return out


def drift(a, b):
    """2つの集計で、値が違う（片方にしかないものも含む）キーを並べて返す。"""
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


class Rollup:
    """明細の追加・削除・個数の変更・分類の変更・注文の店の変更のたびに、集計を足し引きで直す。

    orders・products・stores は写して持つ（渡したものは変えない）。
    個数も金額も 0 になったグループは消す。
    """

    def __init__(self, orders, products, stores):
        self.orders = copy.deepcopy(orders)
        self.products = copy.deepcopy(products)
        self.stores = copy.deepcopy(stores)
        self.lines = {}
        self.totals = {}

    def _apply(self, ln, sign):
        k = key(ln, self.orders, self.products, self.stores)
        g = self.totals.setdefault(k, {"amount": 0, "qty": 0})
        g["amount"] += sign * ln["qty"] * ln["price"]
        g["qty"] += sign * ln["qty"]
        if g["amount"] == 0 and g["qty"] == 0:
            del self.totals[k]

    def add(self, line):
        """明細を足す。同じ (order_id, line) がすでにあれば ValueError。"""
        k = (line["order_id"], line["line"])
        if k in self.lines:
            raise ValueError(f"明細 {k} はもうあります")
        self.lines[k] = dict(line)
        self._apply(self.lines[k], +1)

    def remove(self, order_id, line):
        self._apply(self.lines.pop((order_id, line)), -1)

    def change_qty(self, order_id, line, qty):
        ln = self.lines[(order_id, line)]
        self._apply(ln, -1)
        ln["qty"] = qty
        self._apply(ln, +1)

    def _move(self, affected, change):
        for ln in affected:
            self._apply(ln, -1)
        change()
        for ln in affected:
            self._apply(ln, +1)

    def recategorize(self, product_id, category):
        """品物の分類を変える。その品物の明細を、古いグループから新しいグループに移す。"""
        affected = [ln for ln in self.lines.values() if ln["product_id"] == product_id]
        self._move(affected, lambda: self.products[product_id].update(category=category))

    def move_order(self, order_id, store_id):
        """注文の店を変える（地域が変わることがある）。"""
        affected = [ln for ln in self.lines.values() if ln["order_id"] == order_id]
        self._move(affected, lambda: self.orders[order_id].update(store_id=store_id))

    def snapshot(self):
        return copy.deepcopy(self.totals)
