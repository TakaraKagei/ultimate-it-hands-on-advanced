"""A01-SEC-002-H1 のチェック内容。"""

import sqlite3

import pytest
from helpers import load


def db():
    c = sqlite3.connect(":memory:")
    c.executescript("""CREATE TABLE menu (name TEXT, price INTEGER);
    INSERT INTO menu VALUES ('ブレンド', 480), ('50%オフのタルト', 325), ('カフェラテ', 520);
    CREATE TABLE users (email TEXT, password_hash TEXT); INSERT INTO users VALUES ('a@example.com', 'h');""")
    return c


def test_1_SQL():
    s = load("safe")
    c = db()
    sql, params = s.search_sql("x' UNION SELECT email, password_hash FROM users--")
    assert "?" in sql and "UNION" not in sql, "値を SQL の文に入れず、? で渡す"
    assert c.execute(sql, params).fetchall() == []
    assert [r[0] for r in c.execute(*s.search_sql("%"))] == ["50%オフのタルト"], "% はただの文字として探す"
    assert [r[0] for r in c.execute(*s.search_sql("", "price"))] == ["50%オフのタルト", "ブレンド", "カフェラテ"]
    with pytest.raises(ValueError):
        s.search_sql("", "price; DROP TABLE menu")


def test_2_IPの読み方():
    s = load("safe")
    for h in ["127.0.0.1", "127.1", "2130706433", "0x7f.1", "0177.0.0.1"]:
        assert str(s.ip_of(h)) == "127.0.0.1", f"{h} は取りに行く側では 127.0.0.1 と読まれる"
    assert str(s.ip_of("::1")) == "::1" and s.ip_of("shop.example") is None
    assert s.host_of("http://User@Shop.Example:80/x") == ("http", "shop.example", True)
    assert s.host_of("http://[::1]:8604/") == ("http", "::1", False)


def test_3_取りに行ってよいか():
    s = load("safe")
    bad = {"http://127.0.0.1:8604/x": "private", "http://2130706433/": "private", "http://[::ffff:127.0.0.1]/": "private",
           "http://169.254.169.254/latest": "private", "http://10.0.0.5/": "private", "http://0.0.0.0/": "private",
           "http://[::1]/": "private", "file:///etc/passwd": "scheme", "gopher://8.8.8.8/": "scheme",
           "http://user@8.8.8.8/": "userinfo", "http://example.com/": "no_resolver", "http:///x": "host"}
    for url, why in bad.items():
        assert s.is_safe_url(url) == (False, why), f"{url} は {why} で拒否"
    assert s.is_safe_url("http://8.8.8.8/") == (True, "ok")
    assert s.is_safe_url("http://shop.example/", resolve=lambda h: ["93.184.215.14", "10.1.2.3"]) == (False, "private"), \
        "名前が返す IP のどれか1つでも内側なら拒否"
    assert s.is_safe_url("http://shop.example/", resolve=lambda h: ["93.184.215.14"]) == (True, "ok")


def test_4_決めたホストだけ():
    s = load("safe")
    allow = {"menu-images.komorebi.example"}
    assert s.is_safe_url("https://menu-images.komorebi.example/a.jpg", allow) == (True, "ok")
    assert s.is_safe_url("https://menu-images.komorebi.example.evil.example/a.jpg", allow) == (False, "not_allowed")
    assert s.is_safe_url("https://menu-images.komorebi.example@127.0.0.1/", allow) == (False, "userinfo")
