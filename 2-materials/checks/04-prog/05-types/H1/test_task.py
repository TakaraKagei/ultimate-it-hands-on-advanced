"""A01-PROG-005-H1 のチェック内容。"""

import re

from helpers import load, mypy_check

MISUSE = '''from generic import Cache, Page, first, group_by

reveal_type(first([1, 2]))
reveal_type(first(("a", "b")))
reveal_type(group_by(["a", "bb"], len))
p = Page(items=(1, 2), total=2)
reveal_type(p.map(str))
c: Cache[str, int] = Cache()
reveal_type(c.get("a"))
c.put("a", "x")
group_by([[1], [2]], lambda x: x)
'''


def test_1_動き():
    G = load("generic")
    assert G.first([]) is None and G.first([3, 4]) == 3 and G.first("ab") == "a"
    assert G.group_by(["a", "bb", "c"], len) == {1: ["a", "c"], 2: ["bb"]}
    p = G.Page(items=(1, 2, 3), total=10)
    q = p.map(lambda x: x * 10)
    assert q == G.Page(items=(10, 20, 30), total=10) and p.items == (1, 2, 3)
    try:
        p.total = 3
    except AttributeError:
        pass
    else:
        raise AssertionError("Page は変えられない（frozen）")


def test_2_キャッシュ():
    G = load("generic")
    c = G.Cache(limit=2)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1          # a を使ったので、いちばん古いのは b
    c.put("c", 3)
    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3 and len(c) == 2
    c.put("a", 9)
    assert c.get("a") == 9 and len(c) == 2
    try:
        G.Cache(limit=0)
    except ValueError:
        pass
    else:
        raise AssertionError("limit は1以上")


def test_3_strictで通る():
    out = [x for x in mypy_check(["generic.py"]) if ": error:" in x]
    assert out == [], "mypy --strict のエラー：\n" + "\n".join(out)


def test_4_型が正しく伝わる():
    out = mypy_check(["generic.py"], {"misuse.py": MISUSE})
    rev = [re.sub(r"builtins\.|generic\.", "", x.split('Revealed type is "')[1].rstrip('"'))
           for x in out if "Revealed type" in x]
    assert rev == ["int | None", "str | None", "dict[int, list[str]]", "Page[str]", "int | None"], \
        "reveal_type の結果：" + str(rev) + "（Any や object になっていないか）"
    errs = [x for x in out if ": error:" in x and x.startswith("misuse.py")]
    lines = sorted(int(x.split(":")[1]) for x in errs)
    assert lines == [10, 11], "まちがった使い方（10行目：値の型、11行目：ハッシュできないキー）を mypy が見つける\n" + "\n".join(out)
