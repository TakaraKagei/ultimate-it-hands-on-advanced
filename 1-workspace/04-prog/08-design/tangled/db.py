import os
import sqlite3
from datetime import datetime

from tangled import models

CONN = sqlite3.connect(os.environ.get("CAFE_DB", "cafe.db"))
CONN.execute("CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, name TEXT, rank TEXT, email TEXT)")
CONN.execute("CREATE TABLE IF NOT EXISTS orders (member_id TEXT, total INTEGER, at TEXT)")


def add_member(member_id, name, rank, email):
    CONN.execute("INSERT INTO members VALUES (?, ?, ?, ?)", (member_id, name, rank, email))
    CONN.commit()


def get_member(member_id):
    row = CONN.execute("SELECT id, name, rank, email FROM members WHERE id = ?", (member_id,)).fetchone()
    return dict(zip(["id", "name", "rank", "email"], row)) if row else None


def count_orders(member_id):
    return CONN.execute("SELECT COUNT(*) FROM orders WHERE member_id = ?", (member_id,)).fetchone()[0]


def add_order(order):
    if not isinstance(order, models.Order):
        raise TypeError("Order を渡す")
    CONN.execute("INSERT INTO orders VALUES (?, ?, ?)", (order.member_id, order.total, datetime.now().isoformat()))
    CONN.commit()


def sales_on(day):
    row = CONN.execute("SELECT COALESCE(SUM(total), 0) FROM orders WHERE substr(at, 1, 10) = ?", (day.isoformat(),))
    return row.fetchone()[0]
