"""A01-CAP-001-H1 のチェック内容。"""

import importlib.util
import json

from helpers import TARGET


def _mod():
    spec = importlib.util.spec_from_file_location("estimate", TARGET / "spec" / "estimate.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _a():
    return json.loads((TARGET / "fixtures" / "assumptions.json").read_text(encoding="utf-8"))


def test_1_開く回数と呼ぶ回数():
    n = _mod().estimate(_a())
    assert n["opens"] == 200_000 and n["calls"] == 1_600_000


def test_2_ピーク():
    n = _mod().estimate(_a())
    assert abs(n["window_rps"] - 933.3) < 0.06, "35% が 10 分（600 秒）に集まる"
    assert n["peak_rps"] == 1400, "いちばん混む 1 秒は 1.5 倍。切り上げ"


def test_3_台数():
    m = _mod()
    assert m.estimate(_a())["servers"] == 7, "1,400 × 1.3 ÷ 300 を切り上げ"
    assert m.estimate({**_a(), "spike": 3.0})["servers"] == 13


def test_4_約束の数():
    n = _mod().estimate(_a())
    assert abs(n["error_budget_s"] - 43.2) < 0.05, "12 時間の 0.1%"
    assert (n["p99_ms"], n["availability"], n["stock"], n["max_per_order"], n["oversell"]) == (300, 0.999, 5000, 5, 0)


def test_5_前提を変えても計算する():
    n = _mod().estimate({**_a(), "members": 400_000, "per_server_rps": 100})
    assert n["peak_rps"] == 700 and n["servers"] == 10
