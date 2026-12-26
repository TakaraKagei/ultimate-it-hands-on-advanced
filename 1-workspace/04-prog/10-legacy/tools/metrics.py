"""関数ごとの、行の数・入れ子の深さ・分かれ道の数を出す。

    python 04-prog/10-legacy/tools/metrics.py 04-prog/10-legacy/legacy/billing.py
"""

import ast
import sys
from pathlib import Path

NEST = (ast.If, ast.For, ast.While, ast.Try, ast.With)


def depth(node, d=0):
    return max([d] + [depth(c, d + isinstance(c, NEST)) for c in ast.iter_child_nodes(node)])


tree = ast.parse(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(f"{'関数':20} {'行':>4} {'深さ':>4} {'分かれ道':>6}  global")
for f in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
    br = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.IfExp)) for n in ast.walk(f))
    g = "使う" if any(isinstance(n, ast.Global) for n in ast.walk(f)) else ""
    print(f"{f.name:20} {f.end_lineno - f.lineno + 1:4} {depth(f):4} {br:6}  {g}")
