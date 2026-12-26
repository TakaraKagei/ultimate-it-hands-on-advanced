"""A01-DATA-003-H1 のチェック内容。"""

from helpers import load


def test_1_順番():
    d, p = load("dag"), load("pipeline")
    assert d.toposort(p.DEPS) == ["extract_sales", "extract_stores", "extract_weather", "validate", "load",
                                  "aggregate", "forecast", "report", "notify"]
    assert d.toposort({"b": [], "a": ["c"], "c": []}) == ["b", "c", "a"]


def test_2_輪():
    d, p = load("dag"), load("pipeline")
    assert d.find_cycle(p.DEPS) is None
    bad = dict(p.DEPS, extract_sales=["report"])
    cyc = d.find_cycle(bad)
    assert cyc[0] == cyc[-1] and set(cyc) == {"aggregate", "load", "validate", "extract_sales", "report", "forecast"}
    try:
        d.toposort(bad)
        raise AssertionError("輪があるときは ValueError にする")
    except ValueError:
        pass


def test_3_同時に動かせる組と_影響():
    d, p = load("dag"), load("pipeline")
    assert d.levels(p.DEPS) == [["extract_sales", "extract_stores", "extract_weather"], ["validate"], ["load"],
                                ["aggregate"], ["forecast"], ["report"], ["notify"]]
    assert d.downstream(p.DEPS, "validate") == ["aggregate", "forecast", "load", "notify", "report"]
    assert d.downstream(p.DEPS, "notify") == []


def test_4_いちばん長い道():
    d, p = load("dag"), load("pipeline")
    assert d.critical_path(p.DEPS, p.DURATION) == (69, ["extract_weather", "aggregate", "forecast", "report", "notify"])
    assert sum(p.DURATION.values()) == 96
