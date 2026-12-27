"""A01-WEB-007-H2 のチェック内容。"""

from helpers import load


def _menu(v, ids, keyed=True):
    return v.h("ul", {"class": "menu"}, [v.h("li", {"key": i} if keyed else {}, f"品 {i}") for i in ids])


def test_1_描く():
    v = load("vdom")
    tree = v.h("li", {"key": "c3", "data-id": "c3"}, "<b>ケーキ</b>", v.h("span", {"class": "price"}, "550円"))
    assert v.render(tree) == '<li data-id="c3">&lt;b&gt;ケーキ&lt;/b&gt;<span class="price">550円</span></li>'


def test_2_属性と文字の差分():
    v = load("vdom")
    a = v.h("p", {"class": "x", "title": "t"}, "a")
    b = v.h("p", {"class": "y"}, "b")
    ops = v.diff(a, b)
    assert ("set_prop", (), ("class", "y")) in ops and ("remove_prop", (), "title") in ops
    assert ("set_text", (0,), "b") in ops
    assert v.diff(v.h("p", {}, "a"), v.h("div", {}, "a")) == [("replace", (), v.h("div", {}, "a"))]


def test_3_keyありの並べかえは動かすだけ():
    v = load("vdom")
    ids = list(range(10))
    assert v.count(v.diff(_menu(v, ids), _menu(v, ids[-1:] + ids[:-1]))) == {"move": 1}
    assert v.count(v.diff(_menu(v, ids), _menu(v, ids[1:]))) == {"remove": 1}
    assert v.count(v.diff(_menu(v, ids), _menu(v, ids[:5] + ["new"] + ids[5:]))) == {"create": 1}
    assert v.count(v.diff(_menu(v, ids), _menu(v, ids[::-1]))) == {"move": 9}


def test_4_keyなしは位置で比べる():
    v = load("vdom")
    ids = list(range(10))
    assert v.count(v.diff(_menu(v, ids, False), _menu(v, ids[-1:] + ids[:-1], False))) == {"set_text": 10}
    assert v.count(v.diff(_menu(v, ids, False), _menu(v, ids[1:], False))) == {"set_text": 9, "remove": 1}
