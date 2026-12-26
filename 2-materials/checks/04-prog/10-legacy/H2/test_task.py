"""A01-PROG-010-H2 のチェック内容。"""

import ast
import random
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from helpers import TARGET, load

NEST = (ast.If, ast.For, ast.While, ast.Try, ast.With)


def legacy():
    sys.path.insert(0, str(TARGET))
    sys.path.insert(0, str(TARGET / "tools"))
    try:
        for k in [k for k in sys.modules if k in ("legacy", "legacy.billing", "inputs")]:
            del sys.modules[k]
        import inputs
        from legacy import billing
    finally:
        sys.path.remove(str(TARGET))
        sys.path.remove(str(TARGET / "tools"))
    return billing, inputs


def run(f, x):
    try:
        out = f(x)
    except ValueError as e:
        return ("ValueError", str(e))
    return ("ok", {**out, "id": out["id"][:12]})


def test_1_同じ動き():
    new = load("billing_new")
    billing, inputs = legacy()
    with tempfile.TemporaryDirectory() as tmp:
        billing.LOG = Path(tmp) / "a.log"
        for x in inputs.make(3000, seed=11):
            want = run(billing.calc_invoice, x)
            got = run(lambda t: new.calc_invoice(t, log_path=Path(tmp) / "b.log"), x)
            assert got == want, f"入力 {x!r}\n  古いコード：{want}\n  あなたの　：{got}"
    edge = ["member=M1;items=coffee*20,cake*21;at=2026-12-23T10:00", "member=M1;rank=silver;items=coffee*3;at=2026-12-23T10:00",
            "member=M1;items=latte;coupon=lunch;at=2026-12-23T11:00", "member=M1;coupon=HALF;at=2026-12-23T11:00"]
    with tempfile.TemporaryDirectory() as tmp:
        billing.LOG = Path(tmp) / "a.log"
        for x in edge:
            assert run(lambda t: new.calc_invoice(t, log_path=Path(tmp) / "b.log"), x) == run(billing.calc_invoice, x), x


def test_2_継ぎ目():
    new = load("billing_new")
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "out" / "x.log"
        out = new.calc_invoice("member=M7;items=tea", now=lambda: datetime(2026, 12, 25, 9, 0), rng=random.Random(1),
                               log_path=log)
        n = random.Random(1).randint(1000, 9999)
        assert out["id"] == f"INV-20261225-{n}", out["id"]
        assert log.read_text(encoding="utf-8") == f"INV-20261225-{n}\tM7\t440\n"
        try:
            new.calc_invoice("items=tea", log_path=log)
        except ValueError:
            pass
        else:
            raise AssertionError("member がなければ ValueError")
        assert len(log.read_text(encoding="utf-8").splitlines()) == 1, "まちがいのときはログを書かない"


def test_3_形():
    tree = ast.parse((TARGET / "billing_new.py").read_text(encoding="utf-8"))
    funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    assert len(funcs) >= 4, "小さな関数に分ける"

    def depth(node, d=0):
        return max([d] + [depth(c, d + isinstance(c, NEST)) for c in ast.iter_child_nodes(node)])

    for f in funcs:
        n = f.end_lineno - f.lineno + 1
        assert n <= 25, f"{f.name} が {n} 行（25行まで）"
        assert depth(f) <= 3, f"{f.name} の入れ子が {depth(f)} 段（3段まで）"
    assert not any(isinstance(n, (ast.Global, ast.Nonlocal)) for n in ast.walk(tree)), "global を使わない"
