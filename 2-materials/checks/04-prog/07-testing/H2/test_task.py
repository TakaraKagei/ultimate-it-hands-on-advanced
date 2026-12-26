"""A01-PROG-007-H2 のチェック内容。"""

import ast
import sys
import tempfile
from pathlib import Path

from helpers import load

SRC = '''def f(a, b):
    if a < b and b > 0:
        return a + 1
    return min(a, b)
'''


def test_1_変える場所():
    M = load("mutate")
    ms = M.mutants(SRC)
    assert [m.desc for m in ms] == ["2行：and → or", "2行：< → <=", "2行：> → >=", "2行：0 → 1",
                                    "3行：+ → -", "3行：1 → 2", "4行：min → max"]
    assert [m.line for m in ms] == [2, 2, 2, 2, 3, 3, 4]
    for m in ms:
        ast.parse(m.source)
        assert m.source != ast.unparse(ast.parse(SRC)), "1か所は変わっている"
    assert "a + 2" in ms[5].source and "a + 1" not in ms[5].source


def test_2_いろいろな記号():
    M = load("mutate")
    src = "x = a - b * c / d // e\ny = a >= b != c <= d == e > f\nz = a or True\nw = max(1, 2)\ns = 'abc'\n"
    descs = [m.desc for m in M.mutants(src)]
    for d in ["1行：- → +", "1行：* → /", "1行：/ → *", "1行：// → *", "2行：>= → >", "2行：!= → ==", "2行：<= → <",
              "2行：== → !=", "2行：> → >=", "3行：or → and", "3行：True → False", "4行：max → min", "4行：1 → 2"]:
        assert d in descs, f"{d} がない：{descs}"
    assert not any("abc" in d for d in descs), "文字は変えない"


def test_3_動かして数える():
    M = load("mutate")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "calc.py").write_text(SRC, encoding="utf-8")
        (t / "test_calc.py").write_text("from calc import f\n\ndef test_f():\n    assert f(1, 5) == 2\n",
                                        encoding="utf-8")
        rep = M.run(t, "calc.py", [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "test_calc.py"])
        assert rep.total == 7
        assert rep.killed + len(rep.survived) == 7 and 0 < rep.killed < 7
        assert "4行：min → max" in rep.survived and "3行：+ → -" not in rep.survived
        assert abs(rep.score - rep.killed / 7) < 1e-9
        assert (t / "calc.py").read_text(encoding="utf-8") == SRC, "終わったら元のファイルは変わっていない"
