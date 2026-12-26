"""A01-DB-004-H1 のチェック内容。"""

from helpers import load


def lm():
    return load("locksim").LockManager()


def test_1_共有と排他():
    m = lm()
    assert m.acquire("A", "x", "S") == "granted"
    assert m.acquire("B", "x", "S") == "granted", "S どうしは同時に持てる"
    assert m.acquire("C", "x", "X") == "wait", "S を持つ人がいれば X は待つ"
    assert m.acquire("D", "x", "S") == "wait", "X が待っている列があれば、あとから来た S も並ぶ（X が飢えない）"
    assert m.holders("x") == {"A": "S", "B": "S"}
    assert m.acquire("A", "x", "S") == "granted", "持っているロックをもう一度取るのは、すぐ granted"
    try:
        m.acquire("A", "x", "Z")
        raise AssertionError("S・X 以外のモードは ValueError")
    except ValueError:
        pass


def test_2_はずすと順に渡る():
    m = lm()
    m.acquire("A", "x", "X")
    assert m.acquire("B", "x", "S") == "wait"
    assert m.acquire("C", "x", "S") == "wait"
    assert m.acquire("D", "x", "X") == "wait"
    assert m.release_all("A") == [("B", "x"), ("C", "x")], "列の先頭から、両立する限り続けて渡す"
    assert m.holders("x") == {"B": "S", "C": "S"}
    assert m.release_all("B") == []
    assert m.release_all("C") == [("D", "x")]
    assert m.holders("x") == {"D": "X"}


def test_3_待ちのグラフ():
    m = lm()
    m.acquire("A", "x", "X")
    m.acquire("B", "y", "X")
    assert m.acquire("A", "y", "S") == "wait"
    assert m.acquire("C", "x", "S") == "wait"
    assert m.waits_for() == {"A": {"B"}, "C": {"A"}}
    assert m.acquire("D", "x", "S") == "wait"
    g = m.waits_for()
    assert g["D"] == {"A"}, "D（S）は、持っている A と、列の前の C（S）のうち、両立しない A だけを待つ"


def test_4_デッドロック():
    m = lm()
    assert m.acquire("A", "x", "X") == "granted"
    assert m.acquire("B", "y", "X") == "granted"
    assert m.acquire("A", "y", "X") == "wait"
    assert m.acquire("B", "x", "X") == "deadlock", "B が x を待つと A→B→A の輪ができる"
    assert "B" not in m.waits_for(), "deadlock を返したら、その待ちは列から消す"
    assert m.release_all("B") == [("A", "y")]
    m = lm()
    for t, r in [("A", 1), ("B", 2), ("C", 3)]:
        m.acquire(t, r, "X")
    assert m.acquire("A", 2, "X") == "wait" and m.acquire("B", 3, "X") == "wait"
    assert m.acquire("C", 1, "X") == "deadlock", "3人の輪"


def test_5_格上げ():
    m = lm()
    m.acquire("A", "x", "S")
    assert m.acquire("A", "x", "X") == "granted", "ほかに持つ人がいなければ、S から X に上げられる"
    assert m.holders("x") == {"A": "X"}
    m = lm()
    m.acquire("A", "x", "S"); m.acquire("B", "x", "S")
    assert m.acquire("A", "x", "X") == "wait"
    assert m.acquire("B", "x", "X") == "deadlock", "2人とも S から X に上げようとすると輪になる"
