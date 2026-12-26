"""A01-DB-004-H2 のチェック内容。"""

from helpers import load


def test_1_読む():
    s = load("serial")
    assert s.parse("r1(x) w2(x) c1 c2") == [("1", "r", "x"), ("2", "w", "x"), ("1", "c", None), ("2", "c", None)]
    assert s.parse("rA(stock) cA") == [("A", "r", "stock"), ("A", "c", None)]
    try:
        s.parse("r1x")
        raise AssertionError("形の違う操作は ValueError")
    except ValueError:
        pass


def test_2_ぶつかりのグラフ():
    s = load("serial")
    g = s.conflict_graph(s.parse("r1(x) w2(x) w1(y) r2(y) r3(z) c1 c2 c3"))
    assert g == {"1": {"2"}, "2": set(), "3": set()}, g
    g = s.conflict_graph(s.parse("r1(x) r2(x) c1 c2"))
    assert g == {"1": set(), "2": set()}, "読むだけならぶつからない"
    g = s.conflict_graph(s.parse("w1(x) w2(x) c1"))
    assert g == {"1": set()}, "確定していないトランザクション（2）は入れない"


def test_3_直列化できるか():
    s = load("serial")
    assert s.serial_order(s.parse("r1(x) w1(x) r2(x) w2(x) c1 c2")) == ["1", "2"]
    assert s.serial_order(s.parse("r1(x) r2(x) w1(x) w2(x) c1 c2")) is None, "なくなる更新"
    assert s.serial_order(s.parse("r1(a) r1(b) r2(a) r2(b) w1(a) w2(b) c1 c2")) is None, "書きこみのゆがみ"
    assert s.serial_order(s.parse("r2(x) w1(x) r3(y) w2(y) c1 c2 c3")) == ["3", "2", "1"]
    assert s.serial_order(s.parse("r1(x) r2(y) c1 c2")) == ["1", "2"], "ぶつからなければ名前の順"


def test_4_やり直し():
    s = load("serial")
    slept, calls = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 4:
            raise s.Retryable("40001")
        return "ok"

    assert s.retry(flaky, tries=5, base=0.1, cap=0.5, sleep=slept.append, rng=lambda: 1.0) == ("ok", 3)
    assert slept == [0.1, 0.2, 0.4], slept
    slept.clear()
    calls.clear()
    try:
        s.retry(lambda: (_ for _ in ()).throw(s.Retryable("x")), tries=3, base=1, cap=1.5, sleep=slept.append,
                rng=lambda: 0.5)
        raise AssertionError("tries 回とも失敗したら、最後の例外を投げる")
    except s.Retryable:
        pass
    assert slept == [0.5, 0.75], "待つのは失敗と失敗のあいだだけ（最後のあとは待たない）・上限 cap"
    try:
        s.retry(lambda: 1 / 0, sleep=slept.append)
        raise AssertionError("Retryable でない例外は、やり直さずにそのまま投げる")
    except ZeroDivisionError:
        pass
