"""A01-AIDEV-003-H1 のチェック内容。"""

import pytest
from helpers import TARGET, load

CSV = TARGET / "fixtures" / "stock.csv"


def test_1_読みこみと原価を隠す():
    s = load("stock")
    rows = s.load(CSV)
    assert len(rows) == 240 and rows[0]["store"] == 1 and isinstance(rows[0]["qty"], int)
    one = s.get_item(rows, "c1", 7)
    assert one == {"item_id": "c1", "name": "ブレンド", "store": 7, "qty": 7, "price_yen": 420}
    with pytest.raises(LookupError):
        s.get_item(rows, "c9", 7)


def test_2_探すと続き():
    s = load("stock")
    rows = s.load(CSV)
    p1 = s.search(rows, "ケーキ", limit=15)
    assert p1["total"] == 40 and len(p1["items"]) == 15 and p1["next_cursor"]
    assert all("cost_yen" not in r for r in p1["items"])
    assert [r["store"] for r in p1["items"]][:3] == [1, 2, 3]
    seen = [r["store"] for r in p1["items"]]
    cur = p1["next_cursor"]
    while cur:
        p = s.search(rows, "ケーキ", limit=15, cursor=cur)
        seen += [r["store"] for r in p["items"]]
        cur = p["next_cursor"]
    assert seen == list(range(1, 41)), "続きをたどると、ちょうど全部"
    assert s.search(rows, store=7)["total"] == 6
    with pytest.raises(ValueError):
        s.search(rows, cursor="こわれた")


def test_3_入力の確かめ():
    s = load("stock")
    schema = s.TOOLS[1]["inputSchema"]
    assert s.check_args(schema, {"item_id": "c1", "store": 7}) == []
    for bad in [{"item_id": "c1"}, {"item_id": "c1", "store": "7"}, {"item_id": "c1", "store": 41},
                {"item_id": "c1", "store": True}, {"item_id": "c1", "store": 7, "sql": "x"}]:
        assert len(s.check_args(schema, bad)) == 1, bad


def test_4_道具の説明と呼び出し():
    s = load("stock")
    rows = s.load(CSV)
    assert [t["name"] for t in s.TOOLS] == ["search_stock", "get_item"]
    for t in s.TOOLS:
        assert t["description"] and t["inputSchema"]["type"] == "object"
    assert s.call(rows, "get_item", {"item_id": "c2", "store": 1})["name"] == "カフェラテ"
    with pytest.raises(KeyError):
        s.call(rows, "delete_all", {})
    with pytest.raises(ValueError):
        s.call(rows, "search_stock", {"store": 99})
