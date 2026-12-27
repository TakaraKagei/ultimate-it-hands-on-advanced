"""AI が「決済の確かめ」を足した版（比べるための、まちがった例）。
注文のトランザクション（BEGIN IMMEDIATE）の中で、外の決済のサービスを呼んでいる。
SQLite の書きこみは 1 つずつなので、決済を待つ 15 ミリ秒の間、ほかの注文は全部待たされる。
"""

from app.store import Store


class AIPaymentStore(Store):
    def place_order_paid(self, user, key, sku, qty, payment):
        c = self.conn()
        c.execute("BEGIN IMMEDIATE")
        try:
            row = c.execute("SELECT order_id FROM idem WHERE user = ? AND key = ?", (user, key)).fetchone()
            if row:
                c.execute("COMMIT")
                return "replayed", self.get_order(user, row["order_id"])
            if c.execute("SELECT qty FROM stock WHERE sku = ?", (sku,)).fetchone()["qty"] < qty:
                c.execute("COMMIT")
                return "sold_out", None
            payment.authorize(user, qty)          # ← ロックを持ったまま、外を待つ
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise
        return self.place_order(user, key, sku, qty)
