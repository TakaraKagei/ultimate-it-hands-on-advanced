"""A01-NET-005-H2 のチェック内容。"""

from helpers import load


def test_1_能動的な確認():
    M = load("health")
    h = M.Health(rise=2, fall=3)
    assert h.is_up("a") is True, "最初は使える"
    assert [h.check("a", False) for _ in range(3)] == [None, None, "down"]
    assert h.is_up("a") is False
    assert h.check("a", False) is None, "すでに外れていれば、変わらない"
    assert [h.check("a", True), h.check("a", False), h.check("a", True), h.check("a", True)] == [None, None, None, "up"], \
        "成功は続けて rise 回。途中で失敗したら数え直す"
    assert h.is_up("a") and h.is_up("b")


def test_2_実際の返事で外す():
    M = load("health")
    h = M.Health(eject_after=3, eject_s=10)
    assert [h.observe("a", s, 1.0) for s in (500, None, 200)] == [False, False, False], "成功で数え直す"
    assert [h.observe("a", s, 2.0) for s in (502, None, 503)] == [False, False, True]
    assert h.is_up("a", 5.0) is False and h.is_up("a", 12.0) is True, "eject_s 秒たてば戻る"
    assert h.observe("a", 404, 13.0) is False, "4xx は振り分け先の故障ではない"
    assert h.is_up("b", 5.0)


def test_3_まちがった設定():
    M = load("health")
    for kw in ({"rise": 0}, {"fall": 0}, {"eject_after": 0}, {"eject_s": -1}):
        try:
            M.Health(**kw)
        except ValueError:
            continue
        raise AssertionError(f"Health({kw}) は ValueError")
