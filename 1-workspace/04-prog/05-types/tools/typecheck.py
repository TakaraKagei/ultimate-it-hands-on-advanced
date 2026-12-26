"""mypy の強さを変えて、エラーの数と、型が付いている関数の割合を出す（作業フォルダの .venv で動かす）。

    python 04-prog/05-types/tools/typecheck.py 04-prog/05-types/shop
    python 04-prog/05-types/tools/typecheck.py 04-prog/05-types/typed_shop.py --show
"""

import ast
import sys
from pathlib import Path

from mypy import api

MODES = {
    "ふつう": [],
    "型のない関数も中を見る": ["--check-untyped-defs"],
    "strict": ["--strict"],
}


def coverage(paths):
    total = typed = 0
    for p in paths:
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                total += 1
                args = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
                args = [a for a in args if a.arg not in ("self", "cls")]
                if node.returns is not None and all(a.annotation is not None for a in args):
                    typed += 1
    return typed, total


def main(argv):
    target = Path(argv[0])
    files = sorted(target.rglob("*.py")) if target.is_dir() else [target]
    typed, total = coverage(files)
    print(f"型が全部付いている関数：{typed} / {total}")
    root = target if target.is_dir() else target.parent
    for name, flags in MODES.items():
        out, err, code = api.run([*flags, "--no-incremental", "--cache-dir", "/dev/null",
                                  "--python-version", "3.14", str(target)])
        errors = [x for x in out.splitlines() if ": error:" in x]
        print(f"{name:<14} エラー {len(errors)} 件")
        if "--show" in argv:
            for e in errors:
                print("   ", e.replace(str(root) + "/", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
