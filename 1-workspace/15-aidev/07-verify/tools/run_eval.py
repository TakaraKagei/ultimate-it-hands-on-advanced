"""AI の 5 つの案を確かめる：AI のテスト・仕様から書いたテスト・ミューテーションテスト。

    python 15-aidev/07-verify/tools/run_eval.py
"""

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import evaluate  # noqa: E402
import mutate  # noqa: E402

F = L / "fixtures"
rows = evaluate.evaluate(F / "candidates", F / "ai_tests", L / "test_spec.py")
print(f"{'案':<4}{'AI のテスト':<12}{'仕様のテスト':<12}落ちたテスト")
for r in rows:
    print(f"{r['cand']:<4}{'合格' if r['ai_pass'] else '不合格':<12}{'合格' if r['spec_pass'] else '不合格':<12}{', '.join(r['spec_failed'])}")
s = evaluate.summary(rows)
print(f"pass@1：AI のテストで {s['pass@1_ai']}・仕様のテストで {s['pass@1_spec']}　pass@3：{s['pass@3_ai']}・{s['pass@3_spec']}")

mut = {}
for c in ("c1", "c5"):
    for label, test, name in (("AI のテスト", F / "ai_tests" / f"test_{c}.py", c), ("仕様のテスト", L / "test_spec.py", "candidate")):
        d = Path(tempfile.mkdtemp())
        shutil.copy(F / "candidates" / f"{c}.py", d / f"{name}.py")
        shutil.copy(test, d / test.name)
        t0 = time.perf_counter()
        r = mutate.score(d / f"{name}.py", d / test.name)
        r["seconds"] = round(time.perf_counter() - t0, 1)
        shutil.rmtree(d)
        mut[f"{c} / {label}"] = r
        print(f"{c} を {label} で：{r['killed']}/{r['total']} を見つけた（{r['score']:.0%}・{r['seconds']} 秒）")
        for m in r["survived"]:
            print(f"    生き残り {m['id']} {m['line']} 行目 {m['desc']}")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "eval.json").write_text(json.dumps({"rows": rows, "summary": s, "mutation": mut}, ensure_ascii=False, indent=1))
