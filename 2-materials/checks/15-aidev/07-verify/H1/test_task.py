"""A01-AIDEV-007-H1 のチェック内容。"""

import ast
import shutil
import tempfile
from pathlib import Path

from helpers import TARGET, load

SRC = '''def grade(score):
    if score < 0 or score > 100:
        raise ValueError("bad")
    if score >= 80:
        return "A"
    return "B"
'''
GOOD = '''import unittest
from g import grade


class T(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(grade(80), "A")
        self.assertEqual(grade(79), "B")
        self.assertEqual(grade(0), "B")
        self.assertEqual(grade(100), "A")
        for bad in (-1, 101):
            with self.assertRaises(ValueError):
                grade(bad)
'''
WEAK = '''import unittest
from g import grade


class T(unittest.TestCase):
    def test_a(self):
        self.assertEqual(grade(95), "A")
'''


def test_1_変異体を作る():
    ms = load("mutate").mutants(SRC)
    descs = [m["desc"] for m in ms]
    assert "< → <=" in descs and ">= → >" in descs and "or → and" in descs and "80 → 81" in descs
    assert all(m["source"] != SRC and m["id"].startswith("m") for m in ms)
    assert len({m["source"] for m in ms}) == len(ms), "同じ変異体が重なっています"
    assert [m["id"] for m in ms] == [f"m{i}" for i in range(1, len(ms) + 1)]


def test_2_1か所だけ変える():
    mu = load("mutate")
    for m in mu.mutants(SRC):
        diff = [a for a, b in zip(ast.unparse(ast.parse(SRC)).splitlines(), m["source"].splitlines()) if a != b]
        assert len(diff) == 1, m


def test_3_テストを動かす():
    mu = load("mutate")
    assert mu.run_suite(SRC, "g", GOOD, "test_g")[0] is True
    assert mu.run_suite(SRC.replace(">= 80", ">= 81"), "g", GOOD, "test_g")[0] is False


def test_4_点数():
    mu = load("mutate")
    d = Path(tempfile.mkdtemp())
    try:
        (d / "g.py").write_text(SRC)
        (d / "test_good.py").write_text(GOOD)
        (d / "test_weak.py").write_text(WEAK)
        good = mu.score(d / "g.py", d / "test_good.py")
        weak = mu.score(d / "g.py", d / "test_weak.py")
        assert good["total"] == weak["total"] == 7
        assert good["score"] == 1.0 and good["survived"] == []
        assert weak["score"] < 0.6 and weak["killed"] + len(weak["survived"]) == weak["total"]
        assert {"id", "line", "desc"} <= set(weak["survived"][0])
    finally:
        shutil.rmtree(d)


def test_5_元で落ちるテストは受けつけない():
    mu = load("mutate")
    d = Path(tempfile.mkdtemp())
    try:
        (d / "g.py").write_text(SRC.replace('return "B"', 'return "C"'))
        (d / "test_good.py").write_text(GOOD)
        try:
            mu.score(d / "g.py", d / "test_good.py")
        except ValueError:
            return
        raise AssertionError("元のコードで落ちるときは ValueError にしてください")
    finally:
        shutil.rmtree(d)


def test_6_候補のc1で():
    mu = load("mutate")
    d = Path(tempfile.mkdtemp())
    try:
        shutil.copy(TARGET / "fixtures" / "candidates" / "c1.py", d / "c1.py")
        shutil.copy(TARGET / "fixtures" / "ai_tests" / "test_c1.py", d / "test_c1.py")
        r = mu.score(d / "c1.py", d / "test_c1.py")
        assert r["total"] == 18 and r["killed"] == 11
    finally:
        shutil.rmtree(d)
