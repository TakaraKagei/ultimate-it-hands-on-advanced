"""レビューするプルリクエストの場面を作る：店のアプリのリポジトリと、山田さんの大きなブランチ。

    python 05-git/05-review/tools/make_pr.py [作る場所]      # 省略すると 05-git/05-review/out/shop

main（もとの版）と yamada/refactor（約3,000行の変更）を作る。もうあれば作り直す。
"""

import json
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
T0 = 1798178400

POINTS_BASE = '''"""ポイントの計算。"""


def earn(total, rank="normal"):
    """会計の金額 total から、たまるポイント（1%・2%・3%、1点未満は切り捨て）。"""
    rate = {"normal": 1, "silver": 2, "gold": 3}[rank]
    return total * rate // 100
'''
POINTS_HEAD = POINTS_BASE.replace("（1%・2%・3%、1点未満は切り捨て）", "（1%・2%・3%）").replace(
    "return total * rate // 100", "return round(total * rate / 100)")

ORDERS_BASE = '''"""注文。"""

import sqlite3

SCHEMA = """
create table if not exists members(id integer primary key, name text);
create table if not exists orders(id integer primary key, member_id integer, item text,
                                  total integer, status text default 'open');
"""


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db


def list_orders(db, member_id):
    """会員の注文と会員の名前を、注文の番号の順に。"""
    return db.execute(
        "select o.id, o.item, o.total, m.name from orders o join members m on m.id = o.member_id"
        " where o.member_id = ? order by o.id", (member_id,)).fetchall()


def find_by_item(db, word):
    """品物の名前に word を含む注文。"""
    return db.execute("select id, item from orders where item like ? order by id", (f"%{word}%",)).fetchall()


def cancel(db, order_id, member_id):
    """会員が自分の注文を取り消す。"""
    row = db.execute("select member_id, status from orders where id = ?", (order_id,)).fetchone()
    if row is None:
        raise KeyError(order_id)
    if row[0] != member_id:
        raise PermissionError("ほかの会員の注文は取り消せない")
    db.execute("update orders set status = 'cancelled' where id = ?", (order_id,))
'''
ORDERS_HEAD = '''"""注文。"""

import sqlite3

SCHEMA = """
create table if not exists members(id integer primary key, name text);
create table if not exists orders(id integer primary key, member_id integer, item text,
                                  total integer, status text default 'open');
"""


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db


def member_name(db, member_id):
    return db.execute("select name from members where id = ?", (member_id,)).fetchone()[0]


def list_orders(db, member_id):
    """会員の注文と会員の名前を、注文の番号の順に。"""
    rows = db.execute("select id, item, total, member_id from orders where member_id = ? order by id",
                      (member_id,)).fetchall()
    return [(i, item, total, member_name(db, m)) for i, item, total, m in rows]


def find_by_item(db, word):
    """品物の名前に word を含む注文。"""
    return db.execute(f"select id, item from orders where item like '%{word}%' order by id").fetchall()


def cancel(db, order_id):
    """注文を取り消す。"""
    row = db.execute("select member_id, status from orders where id = ?", (order_id,)).fetchone()
    if row is None:
        raise KeyError(order_id)
    db.execute("update orders set status = 'cancelled' where id = ?", (order_id,))
'''

TEST_POINTS_BASE = '''import unittest

from shop.points import earn


class TestPoints(unittest.TestCase):
    def test_rates(self):
        self.assertEqual(earn(1000), 10)
        self.assertEqual(earn(1000, "gold"), 30)

    def test_round_down(self):
        self.assertEqual(earn(150), 1)
        self.assertEqual(earn(99), 0)
'''
TEST_POINTS_HEAD = TEST_POINTS_BASE.replace("test_round_down", "test_small").replace(
    "self.assertEqual(earn(150), 1)", "self.assertEqual(earn(150), 2)").replace(
    "self.assertEqual(earn(99), 0)", "self.assertEqual(earn(40), 0)")

TEST_ORDERS_BASE = '''import unittest

from shop import orders


def sample():
    db = orders.connect()
    db.executemany("insert into members(id, name) values (?, ?)", [(1, "あおい"), (2, "そら")])
    db.executemany("insert into orders(member_id, item, total) values (?, ?, ?)",
                   [(1, "latte", 520), (2, "cake", 480), (1, "coffee", 450)])
    return db


class TestOrders(unittest.TestCase):
    def test_list(self):
        self.assertEqual(orders.list_orders(sample(), 1), [(1, "latte", 520, "あおい"), (3, "coffee", 450, "あおい")])

    def test_find(self):
        self.assertEqual(orders.find_by_item(sample(), "att"), [(1, "latte")])

    def test_cancel_own(self):
        db = sample()
        orders.cancel(db, 1, 1)
        self.assertEqual(db.execute("select status from orders where id = 1").fetchone()[0], "cancelled")

    def test_cancel_other(self):
        with self.assertRaises(PermissionError):
            orders.cancel(sample(), 2, 1)
'''
TEST_ORDERS_HEAD = TEST_ORDERS_BASE.replace('''        orders.cancel(db, 1, 1)''', '''        orders.cancel(db, 1)''').replace('''
    def test_cancel_other(self):
        with self.assertRaises(PermissionError):
            orders.cancel(sample(), 2, 1)
''', '')

DOCS = ["setup", "menu", "points", "orders", "staff", "release", "faq", "style"]


def menu_module(i, formatted):
    lines = ['"""メニューの値段の計算（自動ではなく手で書いた古いコード）。"""', "", ""]
    for k in range(7):
        lines += [f"def price_{i}_{k}(size='M', extra=0):",
                  f"    base = {{'S': {300 + i + k}, 'M': {350 + i + k}, 'L': {400 + i + k}}}[size]",
                  "    if extra > 0:",
                  f"        base = base + extra * {40 + k}",
                  "    return base", "", ""]
    text = "\n".join(lines).rstrip() + "\n"
    if not formatted:
        out = []
        for line in text.splitlines():
            if line.startswith('"""'):
                out.append(line)
                continue
            indent = len(line) - len(line.lstrip())
            body = line.lstrip()
            for a, b in ((" = ", "="), (", ", ","), (": ", ":"), (" + ", "+"), (" * ", "*"), (" > ", ">")):
                body = body.replace(a, b)
            out.append(" " * indent + body + ("  " if body and k % 2 else ""))
        text = "\n".join(out) + "\n"
    return text


def catalog(seed):
    rng = random.Random(seed)
    items = [{"id": i, "name": f"メニュー{i}", "price": rng.randint(300, 900), "tags": sorted(rng.sample(["hot", "ice", "new", "season", "kids"], 2))}
             for i in range(240)]
    return json.dumps({"generated_by": "menu-export 2.3", "items": items}, ensure_ascii=False, indent=1) + "\n"


def env(minute, who="Komorebi"):
    when = f"{T0 + minute * 60} +0900"
    mail = "yamada@example.com" if who == "Yamada" else "dev@example.com"
    return {**os.environ, "GIT_AUTHOR_NAME": who, "GIT_AUTHOR_EMAIL": mail, "GIT_COMMITTER_NAME": who,
            "GIT_COMMITTER_EMAIL": mail, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def git(repo, *args, minute=0, who="Komorebi"):
    r = subprocess.run(["git", *args], cwd=repo, env=env(minute, who), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()


def write(repo, files):
    for name, text in files.items():
        p = Path(repo) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def make(path):
    path = Path(path)
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    base = {"shop/__init__.py": "", "shop/points.py": POINTS_BASE, "shop/orders.py": ORDERS_BASE,
            "shop/menu/__init__.py": "", "tests/__init__.py": "",
            "tests/test_points.py": TEST_POINTS_BASE, "tests/test_orders.py": TEST_ORDERS_BASE,
            "shop/data/catalog.json": catalog(1),
            ".gitattributes": "shop/data/catalog.json linguist-generated=true\n",
            "README.md": "# こもれび 店のアプリ\n\n`python -m unittest` でテストする。\n"}
    base.update({f"shop/menu/item_{i:02d}.py": menu_module(i, False) for i in range(1, 41)})
    base.update({f"docs/{d}.md": f"# {d}\n\n{d} の説明。\n" * 3 for d in DOCS})
    write(path, base)
    git(path, "add", "-A")
    git(path, "commit", "-qm", "最初の版", minute=0)
    git(path, "switch", "-q", "-c", "yamada/refactor")
    # 1つめ：整形と、ドキュメントの引っ越し
    write(path, {f"shop/menu/item_{i:02d}.py": menu_module(i, True) for i in range(1, 41)})
    (path / "docs" / "guide").mkdir()
    for d in DOCS:
        git(path, "mv", f"docs/{d}.md", f"docs/guide/{d}.md")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "整形とドキュメントの整理", minute=60, who="Yamada")
    # 2つめ：カタログの書き出し直しと、ポイント・注文の「整理」
    write(path, {"shop/data/catalog.json": catalog(2), "shop/points.py": POINTS_HEAD, "shop/orders.py": ORDERS_HEAD})
    git(path, "add", "-A")
    git(path, "commit", "-qm", "リファクタリング", minute=120, who="Yamada")
    # 3つめ：テストを合わせる
    write(path, {"tests/test_points.py": TEST_POINTS_HEAD, "tests/test_orders.py": TEST_ORDERS_HEAD})
    git(path, "add", "-A")
    git(path, "commit", "-qm", "テストを直す", minute=150, who="Yamada")
    git(path, "switch", "-q", "main")
    return path


if __name__ == "__main__":
    where = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "out" / "shop"
    make(where)
    stat = git(where, "diff", "--shortstat", "main", "yamada/refactor")
    print(f"作りました：{where}\n  main と yamada/refactor の違い：{stat.strip()}")
