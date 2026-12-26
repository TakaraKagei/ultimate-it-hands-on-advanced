"""ポイントの計算（テストする対象）。

決まり（仕様）：
- earn：支払い total 円に、会員のランクの率をかけたポイントが付く（1未満は切り捨て）。
  水曜日はキャンペーンで2倍。1回の上限は500ポイント。total が負なら ValueError
- redeem：ポイントは100ポイント単位で使う。使えるのは「残高」と「支払い」のどちらも超えない分まで。
  返す値は (使ったポイント, 使ったあとの残高, 使ったあとの支払い)
- PointService.checkout：会員を探し、ポイントを足す。100ポイント以上付いたら知らせる
"""

import sqlite3
from dataclasses import dataclass

RATE = {"gold": 0.05, "normal": 0.01}
WEDNESDAY = 2          # datetime.weekday() で、月曜が0


def earn(total, rank, campaign=False):
    if total < 0:
        raise ValueError("total は0以上")
    p = int(total * RATE[rank])
    if campaign:
        p *= 2
    return min(p, 500)


def redeem(balance, use, total):
    use = min(use, balance, total)
    use = use // 100 * 100
    return use, balance - use, total - use


@dataclass
class Member:
    id: str
    rank: str
    points: int


class SqliteRepo:
    """会員をデータベースに持つ。"""

    def __init__(self, conn):
        self.conn = conn
        conn.execute("CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, rank TEXT, points INTEGER)")

    def put(self, m):
        self.conn.execute("INSERT INTO members VALUES (?, ?, ?)", (m.id, m.rank, m.points))

    def get(self, member_id):
        row = self.conn.execute("SELECT id, rank, points FROM members WHERE id = ?", (member_id,)).fetchone()
        return Member(*row) if row else None

    def add(self, member_id, points):
        self.conn.execute("UPDATE members SET points = points + ? WHERE id = ?", (points, member_id))


class PointService:
    def __init__(self, repo, clock, notifier):
        self.repo, self.clock, self.notifier = repo, clock, notifier

    def checkout(self, member_id, total):
        m = self.repo.get(member_id)
        if m is None:
            raise KeyError(member_id)
        campaign = self.clock.now().weekday() == WEDNESDAY
        p = earn(total, m.rank, campaign)
        self.repo.add(member_id, p)
        if p >= 100:
            self.notifier.send(member_id, f"{p}ポイント付きました")
        return p


def open_repo(path=":memory:"):
    return SqliteRepo(sqlite3.connect(path))
