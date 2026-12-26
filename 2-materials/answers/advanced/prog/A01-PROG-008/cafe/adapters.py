"""口（ports）の本物の実装。"""

from datetime import datetime
from pathlib import Path

from cafe.domain import Member


class SqliteStore:
    def __init__(self, conn):
        self.conn = conn
        conn.execute("CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, name TEXT, rank TEXT, email TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS orders (member_id TEXT, total INTEGER, at TEXT)")

    def add_member(self, m):
        self.conn.execute("INSERT INTO members VALUES (?, ?, ?, ?)", (m.id, m.name, m.rank, m.email))
        self.conn.commit()

    def get_member(self, member_id):
        row = self.conn.execute("SELECT id, name, rank, email FROM members WHERE id = ?", (member_id,)).fetchone()
        return Member(*row) if row else None

    def count_orders(self, member_id):
        return self.conn.execute("SELECT COUNT(*) FROM orders WHERE member_id = ?", (member_id,)).fetchone()[0]

    def add_order(self, member_id, total, at):
        self.conn.execute("INSERT INTO orders VALUES (?, ?, ?)", (member_id, total, at.isoformat()))
        self.conn.commit()

    def sales_on(self, day):
        q = "SELECT COALESCE(SUM(total), 0) FROM orders WHERE substr(at, 1, 10) = ?"
        return self.conn.execute(q, (day.isoformat(),)).fetchone()[0]


class FileMailer:
    def __init__(self, path):
        self.path = Path(path)

    def send(self, to, body):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(f"{to}\t{body}\n")


class SystemClock:
    def now(self):
        return datetime.now()
