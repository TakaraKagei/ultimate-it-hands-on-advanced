"""07-03 の小さな練習データ（SQLite）。チェックもこのデータを使う。

    python 07-db/03-window/tools/sample_db.py          # out/sample.db を作る（sqlite3 out/sample.db で見られる）

表：stores・calendar・daily_sales（売上のない日は行がない）・product_sales・staff
"""

import sqlite3
import sys
from pathlib import Path

DAYS = [f"2026-12-{d:02d}" for d in range(1, 15)]
SCHEMA = """
create table stores (id integer primary key, name text not null, region text not null);
create table calendar (day text primary key);
create table daily_sales (store_id integer not null, day text not null, sales integer not null,
                          primary key (store_id, day));
create table product_sales (store_id integer not null, product text not null, qty integer not null,
                            primary key (store_id, product));
create table staff (id integer primary key, name text not null, manager_id integer);
"""


def rows():
    stores = [(1, "本店", "東"), (2, "駅前店", "東"), (3, "港店", "西")]
    sales = []
    for s in (1, 2, 3):
        for i, day in enumerate(DAYS):
            if (s, day) in {(2, "2026-12-05"), (3, "2026-12-01"), (3, "2026-12-10"), (3, "2026-12-11")}:
                continue                      # 休みの日・記録のない日
            amount = 30000 + s * 7000 + ((i * 37 + s * 11) % 13) * 1500
            if (s, day) == (2, "2026-12-08"):
                amount = 0                    # 開けたが売上ゼロ
            sales.append((s, day, amount))
    products = []
    menu = ["latte", "coffee", "tea", "cake", "cookie", "sandwich"]
    for s in (1, 2, 3):
        for j, p in enumerate(menu):
            products.append((s, p, [120, 90, 60, 90, 30, 45][j] + ((s * 3 + j * 5) % 4) * 10 * (s % 2)))
    staff = [(1, "北村", None), (2, "大川", 1), (3, "山田", 2), (4, "佐藤", 2), (5, "鈴木", 1), (6, "高橋", 5),
             (7, "田中", 6)]
    return stores, sales, products, staff


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    stores, sales, products, staff = rows()
    db.executemany("insert into stores values (?, ?, ?)", stores)
    db.executemany("insert into calendar values (?)", [(d,) for d in DAYS])
    db.executemany("insert into daily_sales values (?, ?, ?)", sales)
    db.executemany("insert into product_sales values (?, ?, ?)", products)
    db.executemany("insert into staff values (?, ?, ?)", staff)
    db.commit()
    return db


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "out" / "sample.db"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    connect(str(out)).close()
    print(f"作りました：{out}")
