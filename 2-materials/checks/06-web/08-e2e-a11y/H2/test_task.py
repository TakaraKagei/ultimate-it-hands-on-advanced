"""A01-WEB-008-H2 のチェック内容。"""

import time

import pytest
from helpers import load

ITEMS = [("heading", "メニュー"), ("radio", "ブレンド"), ("button", "注文する"), ("button", "カートを見る"),
         ("button", "注文する")]


def test_1_役割で探す():
    e = load("e2e")
    assert e.get_by_role(ITEMS, "radio", "ブレンド") == ("radio", "ブレンド")
    with pytest.raises(LookupError):
        e.get_by_role(ITEMS, "link", "ブレンド")
    with pytest.raises(ValueError):
        e.get_by_role(ITEMS, "button", "注文する")


def test_2_待つ():
    e = load("e2e")
    t0 = time.monotonic()
    ready = lambda: time.monotonic() - t0 > 0.2
    assert e.wait_for(ready, timeout=2, interval=0.02) is True
    assert time.monotonic() - t0 < 1.0, "準備ができたら、すぐに返る"
    t1 = time.monotonic()
    with pytest.raises(TimeoutError):
        e.wait_for(lambda: False, timeout=0.2, interval=0.02)
    assert 0.19 < time.monotonic() - t1 < 1.0
    items = []
    t2 = time.monotonic()

    def later():
        if time.monotonic() - t2 > 0.1:
            items.append(("button", "注文する"))
        return e.get_by_role(items, "button", "注文する")
    assert e.wait_for(later, timeout=2, interval=0.02) == ("button", "注文する"), "見つからない間は待ち続ける"


def test_3_決めた秒と自動で待つ():
    e = load("e2e")
    delays = [0.1, 0.3, 0.6, 0.9, 1.2, 0.2]
    assert e.simulate(delays, "sleep", sleep=0.5) == 3
    assert e.simulate(delays, "wait", timeout=5) == 6


def test_4_Tabの順():
    e = load("e2e")
    els = [
        {"tag": "a", "attrs": {"href": "/"}, "name": "トップ"},
        {"tag": "input", "attrs": {"tabindex": "3"}, "name": "数"},
        {"tag": "div", "attrs": {"onclick": "x"}, "name": "注文する(div)"},
        {"tag": "button", "attrs": {}, "name": "カート"},
        {"tag": "button", "attrs": {"disabled": ""}, "name": "品切れ"},
        {"tag": "div", "attrs": {"tabindex": "0"}, "name": "メモ"},
        {"tag": "input", "attrs": {"tabindex": "1"}, "name": "名前"},
        {"tag": "button", "attrs": {"tabindex": "-1"}, "name": "隠し"},
        {"tag": "a", "attrs": {}, "name": "リンクでない"},
    ]
    assert e.tab_order(els) == ["名前", "数", "トップ", "カート", "メモ"]
