"""あなたの golden.py で、古い請求書の計算の動きを記録し、書き直しと比べる。

    python 04-prog/10-legacy/tools/golden_run.py record            # 古いコードの動きを out/golden.json に記録
    python 04-prog/10-legacy/tools/golden_run.py verify billing_new # 記録と比べる（review.billing_yamada も可）
    python 04-prog/10-legacy/tools/golden_run.py verify billing_new --min   # 少なくした入力だけで比べる
    python 04-prog/10-legacy/tools/golden_run.py coverage          # 行のカバレッジと、少なくした入力の数
"""

import ast
import importlib
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent
sys.path[:0] = [str(FOLDER), str(HERE)]
import golden  # noqa: E402
import inputs  # noqa: E402
from legacy import billing  # noqa: E402

OUT = FOLDER / "out"
TMP = Path(tempfile.mkdtemp())
billing.LOG = TMP / "legacy.log"     # 本物のログを汚さない（モジュールの変数を差しかえる「継ぎ目」）


def norm(o):
    return {**o, "id": o["id"][:12]}   # 末尾の4桁は乱数なので比べない


def target(name):
    mod = importlib.import_module(name)
    f = mod.calc_invoice
    if "log_path" in f.__code__.co_varnames:
        return lambda x: f(x, log_path=TMP / "new.log")
    return f


cmd = sys.argv[1] if len(sys.argv) > 1 else "record"
xs = inputs.make(2000)
if cmd == "record":
    golden.save(golden.record(billing.calc_invoice, xs, norm), OUT / "golden.json")
    golden.save(golden.record(billing.calc_invoice, golden.minimize(billing.calc_invoice, xs), norm), OUT / "golden_min.json")
    print("記録した：out/golden.json（2000件）、out/golden_min.json（行のカバレッジを保つ最小の入力）")
elif cmd == "verify":
    cases = golden.load(OUT / ("golden_min.json" if "--min" in sys.argv else "golden.json"))
    diffs = golden.verify(target(sys.argv[2]), cases, norm)
    print(f"{len(cases)}件のうち、違う動き：{len(diffs)}件")
    for d in diffs[:5]:
        print(f"- 入力：{d.input}\n  記録：{d.expected}\n  今　：{d.actual}")
elif cmd == "coverage":
    cov = golden.line_coverage(billing.calc_invoice, xs)
    small = golden.minimize(billing.calc_invoice, xs)
    src = Path(billing.__file__).read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "calc_invoice")
    stmts = {n.lineno for n in ast.walk(fn) if isinstance(n, ast.stmt) and n is not fn and not isinstance(n, ast.Global)}
    print(f"calc_invoice の文 {len(stmts)} 行のうち、動いた行 {len(stmts & cov)}。同じ行を通る最小の入力：{len(small)}件")
    lines = src.splitlines()
    for no in sorted(stmts - cov):
        print(f"  動かなかった行 {no}: {lines[no - 1].strip()}")
