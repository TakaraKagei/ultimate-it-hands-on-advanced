"""A01-WEB-003-H1 のチェック内容。"""

import sqlite3

from helpers import load


def rows(n, per=3):
    """created が同じ注文が per 件ずつある。"""
    return [{"id": i, "created": 1000 + i // per, "store": "s", "total": 100} for i in range(1, n + 1)]


def test_1_カーソルの読み書き():
    P = load("paging")
    c = P.encode_cursor({"id": 6, "created": 1002})
    assert "=" not in c and "+" not in c and "/" not in c, "URL に入れられる文字だけ"
    assert P.decode_cursor(c) == {"created": 1002, "id": 6}
    assert P.encode_cursor({"id": 6, "created": 1002}) == P.encode_cursor({"created": 1002, "id": 6})
    for bad in ("!!!", "e30", P.encode_cursor({"id": 1})):
        try:
            P.decode_cursor(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} は ValueError にする")


def test_2_offsetのページ():
    P = load("paging")
    r = rows(10)
    page, nxt = P.offset_page(r, 0, 4)
    assert [x["id"] for x in page] == [10, 9, 8, 7] and nxt == 4
    page, nxt = P.offset_page(r, 8, 4)
    assert [x["id"] for x in page] == [2, 1] and nxt is None


def test_3_カーソルのページ():
    P = load("paging")
    r = rows(10)
    seen, cur = [], None
    while True:
        page, cur = P.keyset_page(r, 4, cur)
        seen += [x["id"] for x in page]
        if cur is None:
            break
    assert seen == list(range(10, 0, -1))
    page, nxt = P.keyset_page(rows(8), 4, P.keyset_page(rows(8), 4)[1])
    assert [x["id"] for x in page] == [4, 3, 2, 1] and nxt is None, "ちょうど終わったら次はない"


def test_4_読んでいるあいだに注文が増える():
    P = load("paging")
    r = rows(12)
    page1, nxt_off = P.offset_page(r, 0, 4)
    page1b, cur = P.keyset_page(r, 4)
    r2 = r + [{"id": 13, "created": 2000, "store": "s", "total": 1}, {"id": 14, "created": 2001, "store": "s", "total": 1}]
    page2, _ = P.offset_page(r2, nxt_off, 4)
    assert [x["id"] for x in page2] == [10, 9, 8, 7], "offset では、前のページの注文がまた出る"
    page2b, _ = P.keyset_page(r2, 4, cur)
    assert [x["id"] for x in page2b] == [8, 7, 6, 5], "カーソルなら、続きから"


def test_5_SQL():
    P = load("paging")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, created REAL, store TEXT, total INTEGER)")
    db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", [(x["id"], x["created"], "s", 1) for x in rows(50)])
    sql, p = P.offset_sql(10, 20)
    off = [r[0] for r in db.execute(sql, p)]
    assert off == list(range(30, 20, -1))
    sql, p = P.keyset_sql(10)
    first = [r[0] for r in db.execute(sql, p)]
    assert first == list(range(50, 39, -1)), "次があるかを知るため、limit+1 件取る"
    cur = P.encode_cursor({"created": 1000 + 31 // 3, "id": 31})
    sql, p = P.keyset_sql(10, cur)
    assert [r[0] for r in db.execute(sql, p)][:10] == off
    assert "OFFSET" not in sql.upper(), "カーソルでは OFFSET を使わない"
