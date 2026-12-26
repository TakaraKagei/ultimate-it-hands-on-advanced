"""ホストの .venv で動かす：2つのテストを、元の points.py と直した版で動かし、カバレッジとミューテーションを測って testing.json に書く。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import trace
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANS = HERE.parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace/04-prog/07-testing"
sys.path.insert(0, str(ANS))
import mutate  # noqa: E402

PY = sys.executable


def workdir(points_src):
    tmp = Path(tempfile.mkdtemp()).resolve()
    (tmp / "review").mkdir()
    shutil.copy(points_src, tmp / "points.py")
    shutil.copy(WS / "review/test_points_yamada.py", tmp / "review/test_points_yamada.py")
    shutil.copy(HERE / "test_points_better.py", tmp / "test_points_better.py")
    shutil.copy(ANS / "proptest.py", tmp / "proptest.py")
    return tmp


def pytest(tmp, test):
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", test], cwd=tmp, capture_output=True,
                       text=True)
    lines = r.stdout.strip().splitlines()
    failed = [x.split("::")[1].split(" ")[0] for x in lines if x.startswith("FAILED")]
    return {"summary": lines[-1] if lines else r.stderr[-200:], "failed": failed}


def coverage(tmp, test):
    code = (f"import sys, trace, pytest; sys.path.insert(0, {str(tmp)!r});"
            f"t = trace.Trace(count=1, trace=0); t.runfunc(pytest.main, ['-q', '-p', 'no:cacheprovider', {test!r}]);"
            "import json; c = t.results().counts;"
            f"print('COV:' + json.dumps(sorted({{l for (f, l) in c if f.endswith('points.py') and f.startswith({str(tmp)!r})}})))")
    r = subprocess.run([PY, "-c", code], cwd=tmp, capture_output=True, text=True)
    hit = set(json.loads([x for x in r.stdout.splitlines() if x.startswith("COV:")][0][4:]))
    import ast
    src = (tmp / "points.py").read_text(encoding="utf-8")
    body_lines = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.FunctionDef):
            for st in node.body:
                if isinstance(st, ast.Expr) and isinstance(getattr(st, "value", None), ast.Constant):
                    continue
                for sub in ast.walk(st):
                    if isinstance(sub, ast.stmt):
                        body_lines.add(sub.lineno)
    return {"executable": len(body_lines), "hit": len(body_lines & hit), "missed": sorted(body_lines - hit)}


res = {"python": sys.version.split()[0]}
for name, src in (("original", WS / "points.py"), ("fixed", HERE / "points_fixed.py")):
    tmp = workdir(src)
    res[name] = {"yamada": pytest(tmp, "review/test_points_yamada.py"), "better": pytest(tmp, "test_points_better.py")}
    if name == "original":
        res["coverage_yamada"] = coverage(tmp, "review/test_points_yamada.py")
    shutil.rmtree(tmp)

# ミューテーション（元の版で、山田さんのテストは通る）
tmp = workdir(WS / "points.py")
rep = mutate.run(tmp, "points.py", [PY, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "review/test_points_yamada.py"])
res["mutation_yamada_original"] = {"total": rep.total, "killed": rep.killed, "score": round(rep.score, 3),
                                   "survived": rep.survived}
shutil.rmtree(tmp)

# ミューテーション（直した版で、どちらのテストも通る状態から）
tmp = workdir(HERE / "points_fixed.py")
for key, test in (("yamada", "review/test_points_yamada.py"), ("better", "test_points_better.py")):
    rep = mutate.run(tmp, "points.py", [PY, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", test])
    res[f"mutation_{key}"] = {"total": rep.total, "killed": rep.killed, "score": round(rep.score, 3),
                              "survived": rep.survived}
shutil.rmtree(tmp)
(HERE / "testing.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
