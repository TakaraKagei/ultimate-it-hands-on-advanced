"""A01-CAP-003-H2 模範解答：決済の確かめ（外のサービス・遅い）を、DB のロックの外で行う。H1・H2 の store.py を使う。"""

from app.store import Store


class PaymentStore(Store):
    def place_order_paid(self, user, key, sku, qty, payment):
        """1. 送り直しならすぐ返す（決済しない） 2. ロックの外で決済を確保（authorize）
        3. 短いトランザクションで注文 4. 注文にならなければ確保を取り消す（void）。"""
        c = self.conn()
        row = c.execute("SELECT order_id FROM idem WHERE user = ? AND key = ?", (user, key)).fetchone()
        if row:
            return self.place_order(user, key, sku, qty)
        auth = payment.authorize(user, qty)
        result, order = self.place_order(user, key, sku, qty)
        if result != "created":
            payment.void(auth)
        return result, order
