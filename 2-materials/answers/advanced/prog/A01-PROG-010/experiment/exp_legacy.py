"""ホストの .venv で動かす：古いコードの動きを記録し、書き直しを比べ、legacy.json に書く。"""

import ast
import functools
import importlib.util
import json
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANS = HERE.parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace/04-prog/10-legacy"
sys.path[:0] = [str(ANS), str(WS), str(WS / "tools"), str(WS / "review"), str(ANS.parent / "A01-PROG-007")]
import billing_new  # noqa: E402
import billing_yamada  # noqa: E402
import golden  # noqa: E402
import inputs  # noqa: E402
import mutate  # noqa: E402  （A01-PROG-007 で作った道具）
from legacy import billing  # noqa: E402

tmp = Path(tempfile.mkdtemp())
billing.LOG = tmp / "legacy.log"
res = {"python": sys.version.split()[0]}


def norm(o):
    return {**o, "id": o["id"][:12]}


def metrics(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    out = {}

    def depth(node, d=0):
        best = d
        for c in ast.iter_child_nodes(node):
            nd = d + 1 if isinstance(c, (ast.If, ast.For, ast.While, ast.Try, ast.With)) else d
            best = max(best, depth(c, nd))
        return best

    for f in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        branches = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.IfExp)) for n in ast.walk(f))
        out[f.name] = {"lines": f.end_lineno - f.lineno + 1, "depth": depth(f), "branches": branches,
                       "global": any(isinstance(n, ast.Global) for n in ast.walk(f))}
    return out


res["metrics_legacy"] = metrics(WS / "legacy/billing.py")
res["metrics_new"] = metrics(ANS / "billing_new.py")

xs = inputs.make(2000, seed=0)
t0 = time.perf_counter()
cases = golden.record(billing.calc_invoice, xs, norm)
res["record_s"] = round(time.perf_counter() - t0, 3)
res["cases"] = len(cases)
res["errors_in_cases"] = sum(1 for c in cases if c["error"])
cov = golden.line_coverage(billing.calc_invoice, xs)
src_lines = len(Path(WS / "legacy/billing.py").read_text(encoding="utf-8").splitlines())
small = golden.minimize(billing.calc_invoice, xs)
_fn = next(n for n in ast.walk(ast.parse((WS / "legacy/billing.py").read_text(encoding="utf-8")))
           if isinstance(n, ast.FunctionDef) and n.name == "calc_invoice")
_stmts = {n.lineno for n in ast.walk(_fn) if isinstance(n, ast.stmt) and n is not _fn and not isinstance(n, ast.Global)}
res["coverage"] = {"lines_hit": len(cov), "file_lines": src_lines, "minimized_inputs": len(small),
                   "minimized_lines": len(golden.line_coverage(billing.calc_invoice, small)),
                   "stmts": len(_stmts), "stmts_hit": len(_stmts & cov), "stmts_missed": sorted(_stmts - cov)}
small_cases = golden.record(billing.calc_invoice, small, norm)

new = functools.partial(billing_new.calc_invoice, log_path=tmp / "new.log")
t0 = time.perf_counter()
res["new_diffs"] = len(golden.verify(new, cases, norm))
res["verify_s"] = round(time.perf_counter() - t0, 3)
billing.LOG.unlink()
for x in xs[:300]:
    try:
        random.seed(5)
        billing.calc_invoice(x)
    except ValueError:
        pass
(tmp / "new.log").unlink()
for x in xs[:300]:
    try:
        new(x, rng=random.Random(5))
    except ValueError:
        pass
res["log_same"] = billing.LOG.read_text(encoding="utf-8") == (tmp / "new.log").read_text(encoding="utf-8")

# 山田さん
d = golden.verify(billing_yamada.calc_invoice, cases, norm)
cat = Counter()
for x in d:
    e, a = x.expected, x.actual
    if e["error"] != a["error"]:
        cat["error:" + (a["error"] or "なし→" + str(e["error"]))[:40]] += 1
        continue
    for k in ("lines", "subtotal", "discount", "tax", "total", "warnings"):
        if e["output"][k] != a["output"][k]:
            cat[k] += 1
res["yamada"] = {"diffs": len(d), "kinds": dict(cat.most_common()),
                 "diffs_on_minimized": len(golden.verify(billing_yamada.calc_invoice, small_cases, norm)),
                 "example_inputs": {}}
for x in d:
    e, a = x.expected, x.actual
    key = "error" if e["error"] != a["error"] else next(k for k in ("lines", "discount", "tax", "warnings", "total")
                                                        if e["output"][k] != a["output"][k])
    if key not in res["yamada"]["example_inputs"]:
        res["yamada"]["example_inputs"][key] = [x.input, e, a]
gold_upper = billing.calc_invoice("member=M1;rank=GOLD;items=cake;at=2026-12-23T10:00")
res["quirks"] = {
    "GOLD_upper_discount": gold_upper["discount"],
    "silver_coffee3_round": billing.calc_invoice("member=M1;rank=silver;items=coffee*3;at=2026-12-23T10:00")["discount"],
    "silver_coffee3_int": int(1350 * 0.05),
    "qty20_in_inputs": any("*20" in x for x in xs),
    "line79_hit": 79 in cov,
}

# 古いコードを1か所ずつ変え、記録（2000件・4件）が気づくか
src = (WS / "legacy/billing.py").read_text(encoding="utf-8")
ms = mutate.mutants(src)
killed_full = killed_small = 0
survived_full = []
for m in ms:
    spec = importlib.util.spec_from_loader("mut", loader=None)
    mod = importlib.util.module_from_spec(spec)
    try:
        exec(compile(m.source, str(WS / "legacy/billing.py"), "exec"), mod.__dict__)
    except Exception:  # noqa: BLE001
        killed_full += 1
        killed_small += 1
        continue
    mod.LOG = tmp / "mut.log"
    if golden.verify(mod.calc_invoice, cases, norm):
        killed_full += 1
    else:
        survived_full.append(m.desc)
    if golden.verify(mod.calc_invoice, small_cases, norm):
        killed_small += 1
res["mutation"] = {"total": len(ms), "killed_full_2000": killed_full, "killed_minimized": killed_small,
                   "survived_full": survived_full}

(HERE / "legacy.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
