"""A01-CAP-004-H2 模範解答：outbox のイベントを送る係と、2 回届いても 1 回だけ数える受け手。"""

import sqlite3


def relay_once(store, publish, limit=100):
    """まだ送っていないイベントを古い順に送る。送れたものから印を付ける。失敗したらそこで止める。送った数を返す。"""
    sent = 0
    for e in store.pending_events(limit):
        try:
            publish(e)
        except Exception:
            break
        store.mark_sent([e["id"]])
        sent += 1
    return sent


class Inbox:
    """ポイントのサービス側。同じイベントが何回届いても、ポイントは 1 回だけ足す。"""

    def __init__(self, path):
        self.c = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
        self.c.executescript("""
            CREATE TABLE IF NOT EXISTS processed (event_id INTEGER PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS points (user TEXT PRIMARY KEY, total INTEGER NOT NULL);
        """)

    def handle(self, event):
        """足したら True、もう受け取っていたら False。"""
        c = self.c
        c.execute("BEGIN IMMEDIATE")
        try:
            if c.execute("INSERT OR IGNORE INTO processed VALUES (?)", (event["id"],)).rowcount == 0:
                c.execute("COMMIT")
                return False
            p = event["payload"]
            c.execute("INSERT INTO points VALUES (?, ?) ON CONFLICT(user) DO UPDATE SET total = total + excluded.total",
                      (p["user"], p["qty"]))
            c.execute("COMMIT")
            return True
        except BaseException:
            c.execute("ROLLBACK")
            raise

    def total(self, user=None):
        if user is None:
            return self.c.execute("SELECT COALESCE(SUM(total), 0) FROM points").fetchone()[0]
        r = self.c.execute("SELECT total FROM points WHERE user = ?", (user,)).fetchone()
        return r[0] if r else 0
