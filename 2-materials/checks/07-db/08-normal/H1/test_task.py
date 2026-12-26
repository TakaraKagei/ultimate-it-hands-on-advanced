"""A01-DB-008-H1 のチェック内容。fixtures/order_sheet.csv は、店で使っていた注文の一覧表（1行が1明細）。"""

import csv

from helpers import TARGET, load

FDS = [(("order_id",), "ordered_at"), (("order_id",), "store_id"), (("store_id",), "store_name"),
       (("store_id",), "region"), (("product_id",), "product_name"), (("product_id",), "category"),
       (("order_id", "line"), "product_id"), (("order_id", "line"), "qty"), (("order_id", "line"), "unit_price")]


def sheet():
    return list(csv.DictReader((TARGET / "fixtures" / "order_sheet.csv").open(encoding="utf-8")))


def clean():
    return [{**r, "region": "中部"} if r["store_id"] == "3" else r for r in sheet()]


def test_1_データで確かめる():
    n = load("normal")
    rows = sheet()
    assert n.holds(rows, ("product_id",), "category")
    assert not n.holds(rows, ("product_id",), "unit_price"), "7月に値上げした。明細の値段は、注文したときの事実"
    assert n.holds(rows, ("product_id", "ordered_at"), "unit_price")
    assert n.conflicts(rows, ("store_id",), "region") == [("3",)], "店3 の地域が1行だけちがう（更新の不整合）"
    assert n.conflicts(rows, ("product_id",), "category") == []


def test_2_関数従属を見つける():
    n = load("normal")
    rows = [{"a": 1, "b": 1, "c": 1, "d": 1}, {"a": 2, "b": 1, "c": 1, "d": 2},
            {"a": 3, "b": 2, "c": 2, "d": 1}, {"a": 4, "b": 2, "c": 2, "d": 2}]
    fds = n.find_fds(rows, max_lhs=2)
    assert (("a",), "b") in fds and (("b",), "c") in fds and (("c",), "b") in fds
    assert (("a", "b"), "c") not in fds, "小さい lhs で決まるなら入れない"
    assert (("b", "d"), "a") in fds and (("c", "d"), "a") in fds
    assert (("d",), "a") not in fds
    assert fds.index((("a",), "b")) < fds.index((("b", "d"), "a")), "lhs の短い順"
    real = n.find_fds(sheet(), max_lhs=1)
    assert (("store_id",), "region") not in real, "不整合な1行があると、データからは見つからない"
    assert (("product_id",), "category") in real


def test_3_キーと違反():
    n = load("normal")
    cols = list(sheet()[0])
    assert n.closure(["order_id"], FDS) == {"order_id", "ordered_at", "store_id", "store_name", "region"}
    assert n.candidate_keys(cols, FDS) == [("order_id", "line")]
    v = {(x["fd"][0], x["fd"][1]): x["kind"] for x in n.violations(cols, FDS)}
    assert v[(("order_id",), "store_id")] == "partial"
    assert v[(("store_id",), "region")] == "transitive"
    assert v[(("product_id",), "category")] == "transitive"
    assert (("order_id", "line"), "qty") not in v
    assert n.candidate_keys(["a", "b", "c"], [(("a",), "b"), (("b",), "a"), (("a",), "c")]) == [("a",), ("b",)]
    assert n.violations(["a", "b", "c"], [(("a",), "b"), (("b",), "a"), (("a",), "c")]) == []


def test_4_分ける():
    n = load("normal")
    cols = list(sheet()[0])
    d = n.decompose(cols, FDS)
    assert sorted(d) == sorted([("order_id", "ordered_at", "store_id"), ("store_id", "store_name", "region"),
                                ("product_id", "product_name", "category"),
                                ("order_id", "line", "product_id", "unit_price", "qty")])
    assert n.minimal_cover([(("a", "b"), "c"), (("a",), "c"), (("a",), "b"), (("b",), "d"), (("a",), "d")]) == \
        [(("a",), "c"), (("a",), "b"), (("b",), "d")]
    assert n.decompose(["a", "b", "c"], [(("a",), "b")]) == [("a", "b"), ("a", "c")], "キーの入った表を足す"


def test_5_つなぎ直せるか():
    n = load("normal")
    cols = list(sheet()[0])
    d = n.decompose(cols, FDS)
    assert n.lossless(clean(), d)
    assert not n.lossless(sheet(), d), "店3 の地域が2通りあると、つなぎ直したときに行が増える"
    bad = [("order_id", "line", "ordered_at", "product_id", "product_name", "category", "unit_price", "qty"),
           ("ordered_at", "store_id", "store_name", "region")]
    assert not n.lossless(clean(), bad), "日付でつなぐと、同じ日のほかの店の行もくっつく"
    assert len(n.natural_join(n.project(clean(), bad[0]), n.project(clean(), bad[1]))) > len(clean())
