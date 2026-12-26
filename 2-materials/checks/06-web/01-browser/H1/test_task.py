"""A01-WEB-001-H1 のチェック内容。例の値は web.dev の CLS の記事のもの。"""

import math

from helpers import load


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


def test_1_面積():
    C = load("cls")
    assert C.union_area([(0, 0, 10, 10)]) == 100
    assert C.union_area([(0, 0, 10, 10), (5, 5, 10, 10)]) == 175, "重なりは1回だけ数える"
    assert C.union_area([(0, 0, 10, 10), (2, 2, 3, 3)]) == 100
    assert C.union_area([(0, 0, 4, 4), (10, 10, 2, 2)]) == 20
    assert C.union_area([]) == 0
    assert C.clip((-5, 90, 20, 20), 100, 100) == (0, 90, 15, 10)
    assert C.clip((200, 0, 10, 10), 100, 100) is None


def test_2_ずれの値():
    C = load("cls")
    i, d, s = C.shift_score((100, 100), [((0, 0, 100, 50), (0, 25, 100, 50))])
    assert close(i, 0.75) and close(d, 0.25) and close(s, 0.1875), "web.dev の例：0.75 × 0.25"
    i, d, s = C.shift_score((200, 100), [((0, 0, 50, 50), (30, 10, 50, 50))])
    assert close(d, 30 / 200), "距離は、横か縦の大きいほうを、表示の長いほうの辺で割る"
    assert close(i, C.union_area([(0, 0, 50, 50), (30, 10, 50, 50)]) / 20000)
    assert C.shift_score((100, 100), [((0, 0, 50, 50), (0, 0, 80, 80))]) == (0.0, 0.0, 0.0), "大きさが変わっただけは数えない"
    i, d, s = C.shift_score((100, 100), [((0, 80, 100, 40), (0, 90, 100, 40))])
    assert close(i, 0.2), "表示の外は数えない"


def test_3_CLSのまとまり():
    C = load("cls")
    v, w = C.cls([(100, 0.05, False), (900, 0.05, False), (1950, 0.2, False)])
    assert close(v, 0.2) and len(w) == 2
    v, w = C.cls([(0, 0.1, False), (500, 0.1, False), (1400, 0.1, False)])
    assert close(v, 0.3) and len(w) == 1, "1秒未満の間なら、同じまとまり"
    ev = [(t, 0.1, False) for t in range(0, 6000, 900)]
    v, w = C.cls(ev)
    assert len(w) == 2 and close(v, 0.6), "まとまりは5秒まで"
    v, _ = C.cls([(0, 0.05, False), (100, 0.5, True)])
    assert close(v, 0.05), "操作の直後のずれは除く"
    assert C.cls([]) == (0.0, []) or C.cls([])[0] == 0


def test_4_目安と75パーセンタイル():
    C = load("cls")
    assert C.p75([1, 2, 3, 4]) == 3 and C.p75([5]) == 5 and C.p75(list(range(1, 101))) == 75
    assert C.is_good("lcp", 2500) and not C.is_good("lcp", 2501)
    assert C.is_good("inp", 200) and not C.is_good("inp", 201)
    assert C.is_good("cls", 0.1) and not C.is_good("cls", 0.11)
