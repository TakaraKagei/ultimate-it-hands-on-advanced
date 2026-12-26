import sqlite3

CONN = sqlite3.connect(":memory:")
CONN.execute("CREATE TABLE IF NOT EXISTS orders (member_id TEXT, total INTEGER)")


def save_order(order):
    CONN.execute("INSERT INTO orders VALUES (?, ?)", (order.member_id, order.total))
