"""A01-PROG-001-H2 のチェック内容。"""

from collections import Counter

from helpers import load

TEXT = """main;build;find_item 6
main;build;parse_day;strptime 3

main;load 1
main;build 2
"""


def test_1_読む():
    F = load("flame")
    c = F.parse_folded(TEXT + "main;load 2\n")
    assert c[("main", "build", "find_item")] == 6 and c[("main", "load")] == 3 and sum(c.values()) == 14
    assert F.parse_folded("a b;c 5")[("a b", "c")] == 5, "最後の空白で分ける"
    try:
        F.parse_folded("main\n")
    except ValueError:
        pass
    else:
        raise AssertionError("数がない行は ValueError")


def test_2_並べる():
    F = load("flame")
    r = F.layout(F.parse_folded(TEXT))
    got = [(x["name"], x["depth"], x["x"], x["width"]) for x in r]
    want = [("main", 0, 0, 12), ("build", 1, 0, 11), ("find_item", 2, 0, 6), ("parse_day", 2, 6, 3),
            ("strptime", 3, 6, 3), ("load", 1, 11, 1)]
    assert sorted(got) == sorted(want)
    assert F.layout(Counter({("b",): 1, ("a",): 2})) == [{"name": "a", "depth": 0, "x": 0, "width": 2},
                                                          {"name": "b", "depth": 0, "x": 2, "width": 1}], "名前の順"


def test_3_SVG():
    F = load("flame")
    r = F.layout(F.parse_folded(TEXT + "main;<lambda> 4\n"))
    svg = F.to_svg(r, width=800, row=20)
    assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>")
    assert svg.count("<rect") == len(r)
    assert "&lt;lambda&gt;" in svg and "<lambda>" not in svg, "名前はエスケープする"
    assert 'height="80"' in svg, "高さ＝深さ×行の高さ"
    assert "find_item" in svg and "<title>" in svg
