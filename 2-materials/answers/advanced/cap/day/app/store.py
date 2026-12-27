"""A01-CAP-002-H1 模範解答：注文の DB（SQLite）。売りすぎない・送り直しで二重にしない・イベントを取りこぼさない。"""

import hashlib
import json
import sqlite3
import threading
import uuid
from datetime import UTC, datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS stock (sku TEXT PRIMARY KEY, qty INTEGER NOT NULL CHECK (qty >= 0), initial INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, user TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL,
                                   status TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS idem (user TEXT NOT NULL, key TEXT NOT NULL, request TEXT NOT NULL, order_id TEXT NOT NULL,
                                 PRIMARY KEY (user, key));
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT NOT NULL, payload TEXT NOT NULL,
                                   created_at TEXT NOT NULL, sent INTEGER NOT NULL DEFAULT 0);
"""


class Store:
    def __init__(self, path, few_ratio=0.1):
        self.path, self.few_ratio = str(path), few_ratio
        self.local = threading.local()
        c = self.conn()
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript(SCHEMA)

    def conn(self):
        c = getattr(self.local, "c", None)
        if c is None:
            c = sqlite3.connect(self.path, timeout=10, isolation_level=None, check_same_thread=False)
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA busy_timeout=10000")
            self.local.c = c
        return c

    def seed(self, sku, qty):
        self.conn().execute("INSERT OR REPLACE INTO stock (sku, qty, initial) VALUES (?, ?, ?)", (sku, qty, qty))

    def place_order(self, user, key, sku, qty):
        """戻り値：("created" | "replayed" | "sold_out" | "no_sku" | "key_reused", 注文の辞書 または None)。"""
        req = hashlib.sha256(json.dumps({"sku": sku, "qty": qty}, sort_keys=True).encode()).hexdigest()
        c = self.conn()
        c.execute("BEGIN IMMEDIATE")
        try:
            row = c.execute("SELECT request, order_id FROM idem WHERE user = ? AND key = ?", (user, key)).fetchone()
            if row:
                c.execute("COMMIT")
                if row["request"] != req:
                    return "key_reused", None
                return "replayed", self.get_order(user, row["order_id"])
            if c.execute("SELECT 1 FROM stock WHERE sku = ?", (sku,)).fetchone() is None:
                c.execute("COMMIT")
                return "no_sku", None
            cur = c.execute("UPDATE stock SET qty = qty - ? WHERE sku = ? AND qty >= ?", (qty, sku, qty))
            if cur.rowcount == 0:
                c.execute("COMMIT")
                return "sold_out", None
            now = datetime.now(UTC).isoformat(timespec="milliseconds")
            order = {"id": uuid.uuid4().hex, "sku": sku, "qty": qty, "status": "confirmed", "created_at": now}
            c.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)",
                      (order["id"], user, sku, qty, order["status"], now))
            c.execute("INSERT INTO idem VALUES (?, ?, ?, ?)", (user, key, req, order["id"]))
            c.execute("INSERT INTO outbox (type, payload, created_at) VALUES (?, ?, ?)",
                      ("order_confirmed", json.dumps({**order, "user": user}, ensure_ascii=False), now))
            c.execute("COMMIT")
            return "created", order
        except BaseException:
            c.execute("ROLLBACK")
            raise

    def get_order(self, user, order_id):
        r = self.conn().execute("SELECT id, sku, qty, status, created_at FROM orders WHERE id = ? AND user = ?",
                                (order_id, user)).fetchone()
        return dict(r) if r else None

    def stock_level(self, sku):
        r = self.conn().execute("SELECT qty, initial FROM stock WHERE sku = ?", (sku,)).fetchone()
        if r is None:
            return None
        if r["qty"] == 0:
            return "none"
        return "few" if r["qty"] <= r["initial"] * self.few_ratio else "many"

    def pending_events(self, limit=100):
        rows = self.conn().execute("SELECT id, type, payload FROM outbox WHERE sent = 0 ORDER BY id LIMIT ?", (limit,))
        return [{"id": r["id"], "type": r["type"], "payload": json.loads(r["payload"])} for r in rows]

    def mark_sent(self, ids):
        self.conn().executemany("UPDATE outbox SET sent = 1 WHERE id = ?", [(i,) for i in ids])

    def counts(self):
        c = self.conn()
        return {"orders": c.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                "sold": c.execute("SELECT COALESCE(SUM(qty), 0) FROM orders").fetchone()[0],
                "events": c.execute("SELECT COUNT(*) FROM outbox").fetchone()[0]}
