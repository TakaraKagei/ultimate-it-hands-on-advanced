"""A01-OPS-005-H1 模範解答：わざと壊した実験の結果を、ふだんの状態の仮説で判定する。"""

import json
import math
from collections import defaultdict

FAULT_AT, FIX_AT = 8000, 16000


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def phase(t_ms):
    return "before" if t_ms < FAULT_AT else ("fault" if t_ms < FIX_AT else "after")


def pct(values, q):
    s = sorted(values)
    return s[max(0, math.ceil(q * len(s)) - 1)] if s else None


def good(r, slo_ms=300):
    """利用者から見て良いリクエスト：200 で、slo_ms 以内。"""
    return r["code"] == 200 and r["ms"] <= slo_ms


def summarize(rows, slo_ms=300):
    """(config, exp, phase) → {"n", "ok", "degraded", "good", "good_rate", "p99"}"""
    g = defaultdict(list)
    for r in rows:
        g[(r["config"], r["exp"], phase(r["t_ms"]))].append(r)
    out = {}
    for k, rs in g.items():
        ok = [r["ms"] for r in rs if r["code"] == 200]
        gd = sum(good(r, slo_ms) for r in rs)
        out[k] = {"n": len(rs), "ok": len(ok), "degraded": sum(r["degraded"] for r in rs), "good": gd,
                  "good_rate": round(gd / len(rs), 4), "p99": pct(ok, 0.99)}
    return out


def hypothesis(summary, min_good=0.99):
    """(config, exp) → 壊した間も、良いリクエストの割合が min_good 以上を保てたか。"""
    return {(c, e): v["good_rate"] >= min_good for (c, e, p), v in summary.items() if p == "fault"}


def blast_radius(rows, config, exp, slo_ms=300):
    """壊した間のリクエストのうち、良くなかったものの割合。"""
    rs = [r for r in rows if r["config"] == config and r["exp"] == exp and phase(r["t_ms"]) == "fault"]
    return round(sum(not good(r, slo_ms) for r in rs) / len(rs), 4)


def calls_per_page(frontend_rows, config, exp):
    """1 ページあたり、品物のサービスを実際に呼んだ回数の平均（skipped は数えない）。"""
    rs = [r for r in frontend_rows if r["config"] == config and r["exp"] == exp]
    n = sum(1 for r in rs for t in r["tries"] if t["res"] != "skipped")
    return round(n / len(rs), 4)
