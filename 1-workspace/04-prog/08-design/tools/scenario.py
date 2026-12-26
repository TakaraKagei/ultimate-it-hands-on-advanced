"""同じ注文の流れを、絡み合った版（tangled）と、あなたの cafe で動かして比べる。

    python 04-prog/08-design/tools/scenario.py
"""

import os
import sqlite3
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent

MEMBERS = [("M1", "佐藤", "gold", "sato@example.com"), ("M2", "鈴木", "normal", "suzuki@example.com")]
STEPS = [
    ("2026-12-23 12:10", "M1", ["latte", "cake"], "LUNCH100"),
    ("2026-12-23 15:00", "M2", ["coffee"], "WELCOME"),
    ("2026-12-23 15:05", "M2", ["coffee"], "WELCOME"),
    ("2026-12-23 16:00", "M1", ["sandwich", "coffee"], "LUNCH100"),
    ("2026-12-23 17:00", "M2", ["tea"], None),
    ("2026-12-23 18:00", "M1", ["sandwich", "sandwich", "latte"], None),
    ("2026-12-24 10:00", "M1", ["cake"], "WELCOME"),
    ("2026-12-24 11:00", "M2", [], None),
    ("2026-12-24 13:59", "M2", ["coffee", "cake"], "LUNCH100"),
    ("2026-12-24 14:30", "M9", ["coffee"], None),
]
DAYS = [date(2026, 12, 23), date(2026, 12, 24)]


def outcome(f):
    try:
        return ("ok", f())
    except (ValueError, KeyError) as e:
        return (type(e).__name__, str(e))


def run_tangled():
    """絡み合った版は、環境変数・作業フォルダ・2つのモジュールの datetime を差しかえないと試せない。"""
    with tempfile.TemporaryDirectory() as tmp:
        old = os.getcwd()
        os.chdir(tmp)
        os.environ["CAFE_DB"] = str(Path(tmp) / "cafe.db")
        sys.path.insert(0, str(FOLDER))
        for k in [k for k in sys.modules if k.startswith("tangled")]:
            del sys.modules[k]
        try:
            from tangled import db, web
            for m in MEMBERS:
                db.add_member(*m)
            results = []
            for when, member, items, coupon in STEPS:
                t = datetime.fromisoformat(when)

                class Fixed(datetime):
                    @classmethod
                    def now(cls, tz=None):
                        return t

                with patch("tangled.pricing.datetime", Fixed), patch("tangled.db.datetime", Fixed):
                    results.append(outcome(lambda: web.handle({"member": member, "items": items, "coupon": coupon})))
            sales = [web.daily(d) for d in DAYS]
            log = Path("out/mail.log")
            mails = [tuple(x.split("\t")) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
            db.CONN.close()
        finally:
            os.chdir(old)
            sys.path.remove(str(FOLDER))
            del os.environ["CAFE_DB"]
        return results, sales, mails


class ListMailer:
    def __init__(self):
        self.sent = []

    def send(self, to, body):
        self.sent.append((to, body))


class StepClock:
    def __init__(self):
        self.t = None

    def now(self):
        return self.t


def run_cafe(folder=FOLDER):
    """作り直した版は、部品を渡すだけで試せる。"""
    sys.path.insert(0, str(folder))
    for k in [k for k in sys.modules if k == "cafe" or k.startswith("cafe.")]:
        del sys.modules[k]
    try:
        from cafe.adapters import SqliteStore
        from cafe.domain import Member
        from cafe.service import OrderService
    finally:
        sys.path.remove(str(folder))
    store = SqliteStore(sqlite3.connect(":memory:"))
    for m in MEMBERS:
        store.add_member(Member(*m))
    mailer, clock = ListMailer(), StepClock()
    svc = OrderService(store, mailer, clock)
    results = []
    for when, member, items, coupon in STEPS:
        clock.t = datetime.fromisoformat(when)
        results.append(outcome(lambda: svc.place(member, items, coupon)))
    return results, [svc.sales(d) for d in DAYS], mailer.sent


if __name__ == "__main__":
    a, b = run_tangled(), run_cafe()
    for i, (x, y) in enumerate(zip(a[0], b[0]), 1):
        mark = "同じ" if x == y else "違う"
        print(f"{i:2} {mark}  tangled={x}  cafe={y}" if x != y else f"{i:2} {mark}  {x}")
    print("売上", "同じ" if a[1] == b[1] else "違う", a[1], b[1])
    print("メール", "同じ" if a[2] == b[2] else "違う", f"{len(a[2])}通")
