"""AI が最初に書いた注文の DB（比べるための、まちがった例）。

- 在庫を読んでから、足りていれば引く（読むと引くの間に、ほかの人が割りこめる）
- Idempotency-Key を見ない
- 注文を書いてから、イベントを別に送る（間で落ちると、イベントが消える）
time.sleep(0.002) は、間で行う確かめ（決済のチェックなど）の時間の代わり。
"""

import sqlite3
import threading
import time
import uuid
from datetime import UTC, datetime


class NaiveStore:
    def __init__(self, path, few_ratio=0.1):
        self.path, self.few_ratio = str(path), few_ratio
        self.local = threading.local()
        c = self.conn()
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""
            CREATE TABLE IF NOT EXISTS stock (sku TEXT PRIMARY KEY, qty INTEGER NOT NULL, initial INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, user TEXT, sku TEXT, qty INTEGER, status TEXT, created_at TEXT);
        """)
        self.events = []

    def conn(self):
        c = getattr(self.local, "c", None)
        if c is None:
            c = sqlite3.connect(self.path, timeout=10, isolation_level=None, check_same_thread=False)
            c.row_factory = sqlite3.Row
            self.local.c = c
        return c

    def seed(self, sku, qty):
        self.conn().execute("INSERT OR REPLACE INTO stock VALUES (?, ?, ?)", (sku, qty, qty))

    def place_order(self, user, key, sku, qty):
        c = self.conn()
        row = c.execute("SELECT qty FROM stock WHERE sku = ?", (sku,)).fetchone()
        if row is None:
            return "no_sku", None
        if row["qty"] < qty:
            return "sold_out", None
        time.sleep(0.002)
        c.execute("UPDATE stock SET qty = ? WHERE sku = ?", (row["qty"] - qty, sku))
        now = datetime.now(UTC).isoformat(timespec="milliseconds")
        order = {"id": uuid.uuid4().hex, "sku": sku, "qty": qty, "status": "confirmed", "created_at": now}
        c.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", (order["id"], user, sku, qty, "confirmed", now))
        self.events.append(order)
        return "created", order

    def get_order(self, user, order_id):
        r = self.conn().execute("SELECT id, sku, qty, status, created_at FROM orders WHERE id = ?", (order_id,)).fetchone()
        return dict(r) if r else None

    def stock_level(self, sku):
        r = self.conn().execute("SELECT qty, initial FROM stock WHERE sku = ?", (sku,)).fetchone()
        if r is None:
            return None
        return "none" if r["qty"] <= 0 else ("few" if r["qty"] <= r["initial"] * self.few_ratio else "many")

    def counts(self):
        c = self.conn()
        return {"orders": c.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                "sold": c.execute("SELECT COALESCE(SUM(qty), 0) FROM orders").fetchone()[0],
                "events": len(self.events)}
