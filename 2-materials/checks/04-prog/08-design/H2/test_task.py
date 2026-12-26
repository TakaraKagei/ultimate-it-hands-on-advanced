"""A01-PROG-008-H2 のチェック内容。"""

import ast
import sqlite3
import tempfile
from datetime import date, datetime
from pathlib import Path

from helpers import TARGET, load

PARTS = ["domain", "ports", "service", "adapters", "main"]
ALLOWED = {   # cafe の中で import してよいもの
    "domain": set(),
    "ports": {"domain"},
    "service": {"domain", "ports"},
    "adapters": {"domain", "ports"},
    "main": {"domain", "ports", "service", "adapters"},
}


def imports(part):
    """(cafe の中の部品, 外のモジュール) の集合。関数の中の import も数える。"""
    tree = ast.parse((TARGET / "cafe" / f"{part}.py").read_text(encoding="utf-8"))
    inner, outer = set(), set()
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                names = [f"cafe.{node.module}" if node.module else f"cafe.{a.name}" for a in node.names]
            else:
                names = [node.module] if node.module != "cafe" else [f"cafe.{a.name}" for a in node.names]
        for n in names:
            if n.startswith("cafe."):
                inner.add(n.split(".")[1])
            else:
                outer.add(n.split(".")[0])
    return inner, outer


class Store:
    """口（ports.Store）のメソッドだけを持つにせもの。"""

    def __init__(self, cafe_domain):
        M = cafe_domain.Member
        self.members = {"M1": M("M1", "佐藤", "gold", "sato@example.com"),
                        "M2": M("M2", "鈴木", "normal", "suzuki@example.com")}
        self.orders = []

    def get_member(self, member_id):
        return self.members.get(member_id)

    def count_orders(self, member_id):
        return sum(1 for o in self.orders if o[0] == member_id)

    def add_order(self, member_id, total, at):
        assert isinstance(at, datetime)
        self.orders.append((member_id, total, at))

    def sales_on(self, day):
        return sum(t for m, t, at in self.orders if at.date() == day)


class Mailer:
    def __init__(self):
        self.sent = []

    def send(self, to, body):
        self.sent.append((to, body))


class Clock:
    def __init__(self):
        self.t = datetime(2026, 12, 23, 12, 0)

    def now(self):
        return self.t


STEPS = [   # tangled で動かした結果
    ("2026-12-23 12:10", "M1", ["latte", "cake"], "LUNCH100", (1000, 200, 800)),
    ("2026-12-23 15:00", "M2", ["coffee"], "WELCOME", (450, 90, 360)),
    ("2026-12-23 15:05", "M2", ["coffee"], "WELCOME", "WELCOME は初めての注文だけ"),
    ("2026-12-23 16:00", "M1", ["sandwich", "coffee"], "LUNCH100", "LUNCH100 は11時〜14時"),
    ("2026-12-23 17:00", "M2", ["tea"], None, "メニューにない：tea"),
    ("2026-12-23 18:00", "M1", ["sandwich", "sandwich", "latte"], None, (1880, 188, 1692)),
    ("2026-12-24 10:00", "M1", ["cake"], "WELCOME", "WELCOME は初めての注文だけ"),
    ("2026-12-24 11:00", "M2", [], None, "注文が空"),
    ("2026-12-24 13:59", "M2", ["coffee", "cake"], "LUNCH100", (930, 100, 830)),
    ("2026-12-24 14:00", "M2", ["coffee"], "LUNCH100", "LUNCH100 は11時〜14時"),
    ("2026-12-24 15:00", "M1", ["coffee"], "HALF", "知らないクーポン：HALF"),
]


def test_1_依存の向き():
    for part in PARTS:
        assert (TARGET / "cafe" / f"{part}.py").exists(), f"cafe/{part}.py がない"
        inner, outer = imports(part)
        extra = inner - ALLOWED[part]
        assert not extra, f"cafe/{part}.py が cafe.{sorted(extra)[0]} を import している（向きが逆）"
        if part in ("domain", "ports", "service"):
            assert not outer & {"sqlite3", "smtplib", "os", "pathlib"}, f"cafe/{part}.py が外のもの（{outer}）を知っている"
    for part in ("domain", "service"):
        src = (TARGET / "cafe" / f"{part}.py").read_text(encoding="utf-8")
        assert "datetime.now" not in src and "date.today" not in src, f"cafe/{part}.py が時刻を自分で取っている"


def test_2_決まり():
    d = load("cafe.domain")
    b = d.price(["latte", "cake"], "gold", "LUNCH100", hour=12, first_order=False)
    assert (b.subtotal, b.discount, b.total) == (1000, 200, 800)
    b = d.price(["coffee"], "normal", "WELCOME", hour=9, first_order=True)
    assert (b.subtotal, b.discount, b.total) == (450, 90, 360)
    b = d.price(["coffee", "cake"], "gold", "WELCOME", hour=9, first_order=True)
    assert (b.subtotal, b.discount, b.total) == (930, 93 + 167, 670), "WELCOME は会員の割引のあとの金額の20%"
    b = d.price(["coffee"], "gold", "LUNCH100", hour=11, first_order=True)
    assert b.total == 450 - 45 - 100
    for args, kw in ((([], "gold"), {}), ((["tea"], "gold"), {}), ((["coffee"], "gold", "LUNCH100"), {"hour": 14}),
                     ((["coffee"], "gold", "WELCOME"), {"first_order": False}), ((["coffee"], "gold", "X"), {})):
        k = {"hour": 12, "first_order": True, **kw}
        try:
            d.price(*args, **k)
        except ValueError:
            continue
        raise AssertionError(f"price{args} {k} は ValueError")
    m = d.Member("M1", "佐藤", "gold", "s@example.com")
    assert d.receipt_mail(m, 800) == "佐藤様 ご注文ありがとうございます。合計 800円"


def test_3_手順_にせものの部品で():
    svc_mod = load("cafe.service")
    import sys
    store, mailer, clock = Store(sys.modules["cafe.domain"]), Mailer(), Clock()
    svc = svc_mod.OrderService(store, mailer, clock)
    for when, member, items, coupon, want in STEPS:
        clock.t = datetime.fromisoformat(when)
        before = (len(store.orders), len(mailer.sent))
        if isinstance(want, str):
            try:
                svc.place(member, items, coupon)
            except ValueError as e:
                assert str(e) == want, f"{when}：{e}"
            else:
                raise AssertionError(f"{when} の注文は ValueError（{want}）")
            assert (len(store.orders), len(mailer.sent)) == before, f"{when}：まちがいのときは、記録もメールもしない"
        else:
            r = svc.place(member, items, coupon)
            assert r == {"member": member, "items": items, "subtotal": want[0], "discount": want[1], "total": want[2]}
            assert store.orders[-1] == (member, want[2], clock.t)
    try:
        svc.place("M9", ["coffee"])
    except KeyError:
        pass
    else:
        raise AssertionError("いない会員は KeyError")
    assert mailer.sent == [("sato@example.com", "佐藤様 ご注文ありがとうございます。合計 800円"),
                           ("suzuki@example.com", "鈴木様 ご注文ありがとうございます。合計 360円"),
                           ("sato@example.com", "佐藤様 ご注文ありがとうございます。合計 1692円"),
                           ("suzuki@example.com", "鈴木様 ご注文ありがとうございます。合計 830円")]
    assert svc.sales(date(2026, 12, 23)) == 2852 and svc.sales(date(2026, 12, 24)) == 830


def test_4_本物の部品():
    a = load("cafe.adapters")
    import sys
    d = sys.modules["cafe.domain"]
    s = a.SqliteStore(sqlite3.connect(":memory:"))
    s.add_member(d.Member("M1", "佐藤", "gold", "s@example.com"))
    assert s.get_member("M1") == d.Member("M1", "佐藤", "gold", "s@example.com") and s.get_member("M9") is None
    s.add_order("M1", 800, datetime(2026, 12, 23, 23, 59))
    s.add_order("M1", 100, datetime(2026, 12, 24, 0, 1))
    assert s.count_orders("M1") == 2 and s.count_orders("M2") == 0
    assert s.sales_on(date(2026, 12, 23)) == 800 and s.sales_on(date(2026, 12, 25)) == 0
    assert isinstance(a.SystemClock().now(), datetime)
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "out" / "mail.log"
        a.FileMailer(f).send("s@example.com", "こんにちは")
        assert f.read_text(encoding="utf-8") == "s@example.com\tこんにちは\n"
        main = load("cafe.main")
        svc, store = main.build(str(Path(tmp) / "c.db"), str(f))
        store.add_member(sys.modules["cafe.domain"].Member("M2", "鈴木", "normal", "z@example.com"))
        assert svc.place("M2", ["coffee"])["total"] == 450
        assert f.read_text(encoding="utf-8").splitlines()[-1] == "z@example.com\t鈴木様 ご注文ありがとうございます。合計 450円"
