"""A01-DATA-002-H1 のチェック内容。"""

from datetime import date

from helpers import TARGET, load

F = TARGET / "fixtures"


def stores(s):
    return {int(r["store_id"]) for r in s.read(F / "stores.csv")[1]}


def test_1_見出し():
    s = load("schema")
    assert s.check_header(s.read(F / "incoming" / "2026-12-01.csv")[0]) == {"missing": [], "extra": []}
    assert s.check_header(s.read(F / "incoming" / "2026-12-04.csv")[0]) == {"missing": ["qty"], "extra": ["quantity"]}


def test_2_値を1つ読む():
    s = load("schema")
    sp = s.SCHEMA
    assert s.parse_value("2026-12-02", sp["date"]) == (date(2026, 12, 2), None)
    assert s.parse_value("2026/12/02", sp["date"])[1] == "type"
    assert s.parse_value("20261202", sp["date"])[1] == "type", "fromisoformat は 20261202 も読めてしまう"
    assert s.parse_value("", sp["sales"]) == (None, "null")
    assert s.parse_value("-3", sp["qty"]) == (-3, "min")
    assert s.parse_value("1.5", sp["qty"])[1] == "type"
    assert s.parse_value("Coffee", sp["category"]) == ("Coffee", "allowed")


def test_3_壊れた日():
    s = load("schema")
    _, rows = s.read(F / "incoming" / "2026-12-02.csv")
    p = s.validate(rows, stores(s))
    assert s.summary(p) == {("date", "type"): 8, ("category", "allowed"): 1, ("qty", "min"): 2, ("sales", "null"): 3,
                            ("key", "duplicate"): 8, ("store_id", "unknown_store"): 1}
    assert p[0] == (258, "date", "type")
    good, bad = s.split(rows, p)
    assert (len(good), len(bad)) == (946, 23)


def test_4_正しい日と_行では見えない日():
    s = load("schema")
    st = stores(s)
    assert s.validate(s.read(F / "history.csv")[1], st) == []
    assert s.validate(s.read(F / "incoming" / "2026-12-01.csv")[1], st) == []
    assert s.validate(s.read(F / "incoming" / "2026-12-03.csv")[1], st) == [], "12/3 は、1 行ずつ見るとすべて正しい"
