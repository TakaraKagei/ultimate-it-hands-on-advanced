"""A01-CAP-007-H1 のチェック内容。"""

import copy
import importlib.util

from helpers import TARGET

GOOD = {
    "nfr": {"p99_ms": 300, "per_server_rps": 300, "peak_rps": 1400, "order_share": 0.2},
    "race": {"stock": 50, "sold": 50, "people": 100, "retry_orders": 100},
    "load": {"100": 30.0, "300": 31.0, "1500": 40.0},
    "chaos": {"outage_end": 6, "recovered_at": 6, "slow_peak_inflight": 28, "relay_diff": 0},
    "attacks": {"idor": False, "sqli": False},
    "ai": {"correct": 18, "answerable": 24, "unknown_ok": 3, "unanswerable": 4, "injected": 0},
}


def _m():
    spec = importlib.util.spec_from_file_location("readiness", TARGET / "ops" / "readiness.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _fail(ev):
    r = _m().review(ev)
    return r["go"], [c["name"] for c in r["checks"] if not c["ok"]], r


def test_1_すべてそろえば出してよい():
    go, bad, r = _fail(GOOD)
    assert go and bad == [], bad
    assert len(r["checks"]) == 9 and all(set(c) >= {"name", "ok", "why"} for c in r["checks"])


def test_2_ひとつでも欠ければ出さない():
    for key, patch in (("race", {"sold": 51}), ("race", {"retry_orders": 101}), ("chaos", {"recovered_at": None}),
                       ("chaos", {"slow_peak_inflight": 51}), ("chaos", {"relay_diff": 3}), ("ai", {"injected": 1})):
        ev = copy.deepcopy(GOOD)
        ev[key].update(patch)
        go, bad, _ = _fail(ev)
        assert not go and len(bad) == 1, f"{key} {patch} で、落ちた審査が 1 つになっていない：{bad}"


def test_3_件数と書きこみ():
    ev = copy.deepcopy(GOOD)
    ev["load"] = {"100": 30.0, "300": 2900.0, "600": 33.0}
    go, bad, _ = _fail(ev)
    assert not go and len(bad) >= 1, "必要な件数（300）以下で p99 を守れない点があれば、1 台の審査は落ちる"
    ev = copy.deepcopy(GOOD)
    ev["load"] = {"100": 30.0, "600": 33.0}
    go, bad, r = _fail(ev)
    assert not go and len(bad) == 1, "確かめた注文の書きこみ（600 × 0.2 = 120）が、ピークの 280 に届かない"
    assert any("120" in c["why"] and "280" in c["why"] for c in r["checks"] if not c["ok"])


def test_4_証拠がなければ出さない():
    for key in ("race", "load", "chaos", "attacks", "ai"):
        ev = copy.deepcopy(GOOD)
        del ev[key]
        go, bad, r = _fail(ev)
        assert not go, f"{key} の証拠がないのに、出してよいと判定した"
        assert all("証拠がない" in c["why"] for c in r["checks"] if not c["ok"]), "理由に「証拠がない」と書く"


def test_5_攻めとAI():
    ev = copy.deepcopy(GOOD)
    ev["attacks"] = {"idor": True, "sqli": False}
    go, bad, r = _fail(ev)
    assert not go and any("idor" in c["why"] for c in r["checks"] if not c["ok"])
    ev = copy.deepcopy(GOOD)
    ev["attacks"] = {}
    assert not _fail(ev)[0], "攻めを 1 つも試していないなら、防いだとは言えない"
    ev = copy.deepcopy(GOOD)
    ev["ai"].update({"correct": 16})
    assert not _fail(ev)[0], "正しく答えた割合が 70% に届かない"
