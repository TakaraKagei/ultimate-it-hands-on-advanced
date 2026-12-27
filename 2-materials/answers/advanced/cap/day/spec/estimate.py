"""A01-CAP-001-H1 模範解答：打ち合わせの数から、非機能要件の数を出す。"""

import json
import math
from pathlib import Path


def estimate(a):
    opens = a["members"] * a["open_share"]
    calls = opens * a["calls_per_open"]
    window_rps = calls * a["peak_share"] / (a["peak_minutes"] * 60)
    peak_rps = math.ceil(window_rps * a["spike"])
    servers = math.ceil(peak_rps * a["headroom"] / a["per_server_rps"])
    budget_s = a["hours"] * 3600 * (1 - a["availability"])
    return {
        "opens": round(opens),
        "calls": round(calls),
        "window_rps": round(window_rps, 1),
        "peak_rps": peak_rps,
        "servers": servers,
        "p99_ms": a["p99_ms"],
        "availability": a["availability"],
        "error_budget_s": round(budget_s, 1),
        "stock": a["stock"],
        "max_per_order": a["max_per_order"],
        "oversell": 0,
    }


if __name__ == "__main__":
    here = Path(__file__).resolve().parent.parent
    a = json.loads((here / "fixtures" / "assumptions.json").read_text(encoding="utf-8"))
    nfr = estimate(a)
    (here / "spec" / "nfr.json").write_text(json.dumps(nfr, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for k, v in nfr.items():
        print(f"{k:<16} {v}")
