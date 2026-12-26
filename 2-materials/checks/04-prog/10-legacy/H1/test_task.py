"""A01-PROG-010-H1 のチェック内容。"""

import importlib.util
import json
import tempfile
from pathlib import Path

from helpers import load

SRC = '''def price(x):
    if x < 0:
        raise ValueError("負")
    if x == 0:
        return {"total": 0, "tags": ()}
    total = x * 2
    if x > 100:
        total -= 10
    return {"total": total, "tags": ("big",) if x > 100 else ()}


def other(x):
    return x
'''


def module(tmp, src=SRC):
    p = Path(tmp) / "m.py"
    p.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(f"m_{abs(hash(src))}", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_1_記録():
    G = load("golden")
    with tempfile.TemporaryDirectory() as tmp:
        m = module(tmp)
        cases = G.record(m.price, [5, -1, 200, 0])
        assert cases[0] == {"input": 5, "output": {"total": 10, "tags": []}, "error": None}
        assert cases[1] == {"input": -1, "output": None, "error": "ValueError: 負"}
        assert cases[2]["output"] == {"total": 390, "tags": ["big"]}
        c = G.record(m.price, [200], normalize=lambda o: {"total": o["total"]})
        assert c[0]["output"] == {"total": 390}
        assert G.run_one(m.price, 7) == {"input": 7, "output": {"total": 14, "tags": []}, "error": None}
        G.save(cases, Path(tmp) / "out" / "g.json")
        assert G.load(Path(tmp) / "out" / "g.json") == cases
        assert json.loads((Path(tmp) / "out" / "g.json").read_text(encoding="utf-8")) == cases


def test_2_比べる():
    G = load("golden")
    with tempfile.TemporaryDirectory() as tmp:
        m = module(tmp)
        cases = G.record(m.price, list(range(-3, 300, 7)))
        assert G.verify(m.price, cases) == []
        m2 = module(tmp, SRC.replace("if x > 100:\n        total", "if x >= 100:\n        total").replace("負", "ふ"))
        diffs = G.verify(m2.price, cases)
        assert [d.input for d in diffs] == [-3], [d.input for d in diffs]
        assert diffs[0].expected == {"output": None, "error": "ValueError: 負"}
        assert diffs[0].actual == {"output": None, "error": "ValueError: ふ"}
        diffs = G.verify(m2.price, G.record(m.price, [100, 101]))
        assert [d.input for d in diffs] == [100] and diffs[0].actual["output"]["total"] == 190


def test_3_行のカバレッジ():
    G = load("golden")
    with tempfile.TemporaryDirectory() as tmp:
        m = module(tmp)
        assert G.line_coverage(m.price, [5]) == {2, 4, 6, 7, 9}
        assert G.line_coverage(m.price, [-1]) == {2, 3}
        assert G.line_coverage(m.price, [5, 200, 0, -1]) == {2, 3, 4, 5, 6, 7, 8, 9}
        assert G.line_coverage(m.other, [1]) == {13}, "func のファイルの行だけ（other だけを動かした）"


def test_4_少なくする():
    G = load("golden")
    with tempfile.TemporaryDirectory() as tmp:
        m = module(tmp)
        xs = [1, 2, 3, 150, 151, -5, 0, 4]
        small = G.minimize(m.price, xs)
        assert small == [150, -5, 0], small
        assert G.line_coverage(m.price, small) == G.line_coverage(m.price, xs)
        assert G.minimize(m.price, [1, 2, 3]) == [1]
