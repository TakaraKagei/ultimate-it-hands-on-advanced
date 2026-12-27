"""A01-AIDEV-007-H2 模範解答：AI の 5 つの案を、AI のテストと、仕様から書いたテストの両方で確かめる。"""

import re
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mutate import run_suite  # noqa: E402


def pass_at_k(n, c, k):
    """n 個の案のうち c 個が正しいとき、k 個を選んで 1 つでも正しいものが入る見込み（偏りのない見積もり）。"""
    if not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("0 <= c <= n、1 <= k <= n にしてください")
    if n - c < k:
        return 1.0
    return 1 - comb(n - c, k) / comb(n, k)


def failed_tests(last_output_lines):
    return sorted(set(re.findall(r"(?:FAIL|ERROR): (\w+)", last_output_lines)))


def evaluate(candidates, ai_tests, spec_test):
    """[{cand, ai_pass, spec_pass, spec_failed}]（候補の名前の順）。"""
    rows = []
    spec_src = Path(spec_test).read_text(encoding="utf-8")
    for c in sorted(Path(candidates).glob("c*.py")):
        src = c.read_text(encoding="utf-8")
        t = Path(ai_tests) / f"test_{c.stem}.py"
        ai_ok, _ = run_suite(src, c.stem, t.read_text(encoding="utf-8"), t.stem)
        spec_ok, detail = _run_verbose(src, spec_src)
        rows.append({"cand": c.stem, "ai_pass": ai_ok, "spec_pass": spec_ok, "spec_failed": detail})
    return rows


def _run_verbose(src, spec_src):
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        Path(d, "candidate.py").write_text(src, encoding="utf-8")
        Path(d, "test_spec.py").write_text(spec_src, encoding="utf-8")
        p = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_spec"], cwd=d, capture_output=True, text=True, timeout=30)
        return p.returncode == 0, failed_tests(p.stdout + p.stderr)


def summary(rows, k_values=(1, 3)):
    n = len(rows)
    out = {"n": n, "ai_pass": sum(r["ai_pass"] for r in rows), "spec_pass": sum(r["spec_pass"] for r in rows)}
    for k in k_values:
        out[f"pass@{k}_ai"] = round(pass_at_k(n, out["ai_pass"], k), 3)
        out[f"pass@{k}_spec"] = round(pass_at_k(n, out["spec_pass"], k), 3)
    return out
