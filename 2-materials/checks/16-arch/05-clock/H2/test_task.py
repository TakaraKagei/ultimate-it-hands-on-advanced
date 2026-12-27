"""A01-ARCH-005-H2 のチェック内容。"""

import random

from helpers import load


def _req():
    rnd = random.Random(1605)
    return sorted((rnd.uniform(0, 20), rnd.choice("ABC")) for _ in range(200))


def test_1_話せる店():
    c = load("cap")
    st = ["A", "B", "C"]
    assert c.reachable("A", 5, (2, 12, {"C"}), st) == {"A", "B"}
    assert c.reachable("C", 5, (2, 12, {"C"}), st) == {"C"}
    assert c.reachable("C", 12, (2, 12, {"C"}), st) == {"A", "B", "C"}
    assert c.reachable("A", 0, None, st) == {"A", "B", "C"}


def test_2_分断なし():
    c = load("cap")
    for mode in ("CP", "AP"):
        r = c.simulate(mode, _req(), 50)
        assert r["sold"] == 50 and r["oversold"] == 0 and r["unavailable"] == 0 and r["sold_out"] == 150


def test_3_CPは断る():
    c = load("cap")
    r = c.simulate("CP", _req(), 50, (2, 12, {"C"}))
    assert r["sold"] == 50 and r["oversold"] == 0
    assert r["unavailable"] == 38 and r["by_store"]["C"] == 3


def test_4_APは売りすぎる():
    c = load("cap")
    r = c.simulate("AP", _req(), 50, (2, 12, {"C"}))
    assert r["unavailable"] == 0 and r["sold"] == 86 and r["oversold"] == 36
    assert r["by_store"] == {"A": 21, "B": 26, "C": 39}


def test_5_書きこみの時間():
    c = load("cap")
    assert c.write_latency("AP", 0) == 1.0
    assert c.write_latency("CP", 0, majority_rtts=[70, 110]) == 71.0
    assert c.write_latency("CP", 0, majority_rtts=[8, 70, 90, 120]) == 71.0, "5 店なら、近いほうから 2 店を待つ"
    try:
        c.simulate("XX", [], 1)
    except ValueError:
        return
    raise AssertionError("知らない mode は ValueError にしてください")
