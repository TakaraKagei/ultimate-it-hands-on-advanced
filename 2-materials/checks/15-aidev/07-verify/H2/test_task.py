"""A01-AIDEV-007-H2 のチェック内容。"""

import shutil
import tempfile
from pathlib import Path

from helpers import TARGET, load

F = TARGET / "fixtures"


def test_1_pass_at_k():
    ev = load("evaluate")
    assert ev.pass_at_k(5, 2, 1) == 0.4
    assert abs(ev.pass_at_k(5, 2, 3) - 0.9) < 1e-9
    assert ev.pass_at_k(5, 0, 3) == 0.0 and ev.pass_at_k(5, 5, 1) == 1.0
    assert ev.pass_at_k(5, 4, 2) == 1.0


def test_2_仕様のテストで正しい案だけが通る():
    ev = load("evaluate")
    rows = ev.evaluate(F / "candidates", F / "ai_tests", TARGET / "test_spec.py")
    assert [r["cand"] for r in rows] == ["c1", "c2", "c3", "c4", "c5"]
    assert all(r["ai_pass"] for r in rows), "AI のテストは、どの案も合格するはずです"
    assert {r["cand"]: r["spec_pass"] for r in rows} == {"c1": True, "c2": False, "c3": False, "c4": False, "c5": True}, \
        "test_spec.py は、c1 と c5 だけを通し、c2・c3・c4 を落とすはずです（仕様の境目を確かめていますか）"
    assert all(r["spec_failed"] for r in rows if not r["spec_pass"])


def test_3_まとめ():
    ev = load("evaluate")
    s = ev.summary(ev.evaluate(F / "candidates", F / "ai_tests", TARGET / "test_spec.py"))
    assert s["ai_pass"] == 5 and s["spec_pass"] == 2
    assert s["pass@1_spec"] == 0.4 and s["pass@3_spec"] == 0.9 and s["pass@1_ai"] == 1.0


def test_4_仕様のテストは変異をほぼすべて見つける():
    mu = load("mutate")
    d = Path(tempfile.mkdtemp())
    try:
        shutil.copy(F / "candidates" / "c1.py", d / "candidate.py")
        shutil.copy(TARGET / "test_spec.py", d / "test_spec.py")
        r = mu.score(d / "candidate.py", d / "test_spec.py")
        assert r["score"] >= 0.95, f"変異を {r['killed']}/{r['total']} しか見つけていません。生き残り：{r['survived']}"
    finally:
        shutil.rmtree(d)
