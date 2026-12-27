"""A01-CAP-007-H2 模範解答：こもれびの日の 1 分ごとの数えから、SLI・エラーバジェット・悪かった時間帯を出す。"""

import json
from pathlib import Path


def load(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def _bad(row, kind):
    """kind が availability なら 5xx の数、latency なら 300 ミリ秒を超えた数。"""
    return row["errors"] if kind == "availability" else row["le1000"] + row["over"]


def sli(rows, route):
    xs = [r for r in rows if r["route"] == route]
    total = sum(r["total"] for r in xs)
    return {"total": total,
            "availability": 1 - sum(_bad(r, "availability") for r in xs) / total,
            "latency": 1 - sum(_bad(r, "latency") for r in xs) / total}


def budget(rows, route, kind, slo):
    """その日の頼みの数に対する、エラーバジェット（許される失敗の数）と使った割合。"""
    xs = [r for r in rows if r["route"] == route]
    total = sum(r["total"] for r in xs)
    allowed = total * (1 - slo)
    bad = sum(_bad(r, kind) for r in xs)
    return {"total": total, "allowed": allowed, "bad": bad, "used": bad / allowed}


def bad_windows(rows, route, kind, slo, window=5, factor=14.4):
    """直近 window 分のバーンレートが factor 以上の分を集め、続いている分をつないで [("10:02", "10:05"), ...] にする。"""
    xs = [r for r in rows if r["route"] == route]
    hot = []
    for i in range(len(xs)):
        w = xs[max(0, i - window + 1):i + 1]
        total = sum(r["total"] for r in w)
        rate = sum(_bad(r, kind) for r in w) / total / (1 - slo) if total else 0.0
        hot.append(rate >= factor)
    out, start = [], None
    for i, h in enumerate(hot):
        if h and start is None:
            start = i
        if not h and start is not None:
            out.append((xs[start]["t"], xs[i - 1]["t"]))
            start = None
    if start is not None:
        out.append((xs[start]["t"], xs[-1]["t"]))
    return out


def report(rows, slos):
    """slos：{route: {"availability": 0.999, "latency": 0.99}}。route ごと・種類ごとの sli・budget・windows。"""
    out = {}
    for route, kinds in slos.items():
        s = sli(rows, route)
        out[route] = {k: {"sli": s[k], "slo": v, **budget(rows, route, k, v), "windows": bad_windows(rows, route, k, v)}
                      for k, v in kinds.items()}
    return out
