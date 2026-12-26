"""A01-OPS-001-H1 の模範解答：SLI を決めて数え、エラーバジェットを計算する。"""

import math


def classify(req, spec, latency_key="client_ms"):
    """"good"・"bad"・"excluded" のどれか。
    spec：{"exclude_paths": [...], "paths": [...] か None（None ならすべて）, "max_ms": 数 か None}。
    exclude_paths にある・paths にない → excluded。状態が 0（返ってこない）か 500 以上 → bad。
    max_ms があり、latency_key の時間が max_ms より長い → bad。それ以外 → good。"""
    if req["path"] in spec.get("exclude_paths", []) or (spec.get("paths") and req["path"] not in spec["paths"]):
        return "excluded"
    if req["status"] == 0 or req["status"] >= 500:
        return "bad"
    if spec.get("max_ms") is not None and req[latency_key] > spec["max_ms"]:
        return "bad"
    return "good"


def sli(reqs, spec, latency_key="client_ms"):
    """{"good", "bad", "excluded", "ratio"}。ratio は good / (good + bad)（数えるものがなければ None）。"""
    c = {"good": 0, "bad": 0, "excluded": 0}
    for r in reqs:
        c[classify(r, spec, latency_key)] += 1
    n = c["good"] + c["bad"]
    return {**c, "ratio": c["good"] / n if n else None}


def budget_report(slo, good, bad):
    """{"allowed": 失敗してよい数, "used": 失敗の数, "remaining": 残り（マイナスもある）, "used_pct": 使った割合（%）}。"""
    allowed = (1 - slo) * (good + bad)
    return {"allowed": allowed, "used": bad, "remaining": allowed - bad, "used_pct": 100 * bad / allowed if allowed else math.inf}


def allowed_downtime(slo, days):
    """全部が失敗する障害なら、days 日のうち何分まで止まってよいか。"""
    return (1 - slo) * days * 24 * 60


def percentile(values, p):
    """最近傍の順位の方法：小さい順に並べ、ceil(p/100 × 個数) 番目（1 から数える）。"""
    xs = sorted(values)
    return xs[max(0, math.ceil(p / 100 * len(xs)) - 1)]
