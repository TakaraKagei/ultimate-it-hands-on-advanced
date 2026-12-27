"""こもれびの日の 1 分ごとの数え（fixtures/day_metrics.jsonl）から、自分の ops/day_report.py で SLI・エラーバジェット・悪かった時間帯を出す。

もし「ふだんの日」に同じ障害が起きていたら、の比べも出す（ピークの 10 分の頼みを、ふだんの数に置きかえる）。

    python 17-cap/day/tools/run_day.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
from ops.day_report import load, report  # noqa: E402

SLOS = {"POST /orders": {"availability": 0.999, "latency": 0.99}, "GET /stock": {"availability": 0.999, "latency": 0.99}}


def per_minute(rows, route):
    xs = [r for r in rows if r["route"] == route]
    return [{"t": r["t"], "total": r["total"], "errors": r["errors"], "slow": r["le1000"] + r["over"]} for r in xs]


def quiet_day(rows):
    """ピークの 10 分（10:00〜10:09）の頼みを 1 分 20 件にして、失敗も同じ割合で減らす。"""
    out = []
    for r in rows:
        r = dict(r)
        if r["route"] == "POST /orders" and "10:00" <= r["t"] <= "10:09":
            k = 20 / r["total"]
            r = {**r, "total": 20, "errors": round(r["errors"] * k),
                 "le100": 20 - round((r["le1000"] + r["over"] + r["le300"]) * k),
                 "le300": round(r["le300"] * k), "le1000": round(r["le1000"] * k), "over": round(r["over"] * k)}
        out.append(r)
    return out


if __name__ == "__main__":
    rows = load(L / "fixtures" / "day_metrics.jsonl")
    rep = report(rows, SLOS)
    for route, kinds in rep.items():
        for kind, x in kinds.items():
            print(f"{route:<13} {kind:<12} SLI {x['sli']:.4%}（SLO {x['slo']:.1%}）"
                  f" 悪かった {x['bad']:>5} 件／許される {x['allowed']:>7.1f} 件 → 予算 {x['used']:>6.0%}"
                  f"  悪かった時間帯 {x['windows'] or 'なし'}")
    q = report(quiet_day(rows), {"POST /orders": {"availability": 0.999}})["POST /orders"]["availability"]
    print(f"ふだんの日なら：注文の失敗 {q['bad']} 件・予算 {q['used']:.0%}")
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "ops.json").write_text(json.dumps({
        "report": rep, "quiet": {"bad": q["bad"], "used": q["used"]},
        "minutes": {route: per_minute(rows, route) for route in SLOS}}, ensure_ascii=False))
