"""A01-OPS-006-H1 模範解答：障害対応の記録から、時間・影響・進め方を数える。"""

import json

SYSTEM = {"change"}          # システムを変える行動


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def first(events, kind, **match):
    for e in events:
        if e["kind"] == kind and all(e.get(k) == v for k, v in match.items()):
            return e["t_min"]
    return None


def mitigated_at(metrics, threshold=0.01):
    """失敗の割合が threshold 以下になり、そのあと最後まで超えなかった最初の分。"""
    t = None
    for m in metrics:
        bad = m["failed"] / m["requests"] > threshold
        if bad:
            t = None
        elif t is None:
            t = m["t_min"]
    return t


def key_times(events, metrics):
    """影響が始まった 0 分からの、知らせ・受けた・宣言・止まった・解決の分。"""
    return {"detect": first(events, "alert"), "ack": first(events, "ack"), "declare": first(events, "declare"),
            "mitigate": mitigated_at(metrics), "resolve": first(events, "resolve")}


def impact(metrics, monthly_requests=13_000_000, slo=0.999):
    """失敗した決済の数と、30 日のエラーバジェットに対する割合（%）。"""
    failed = sum(m["failed"] for m in metrics)
    budget = monthly_requests * (1 - slo)
    return {"failed": failed, "budget_pct": round(100 * failed / budget, 1)}


def update_gaps(events, end=None):
    """関係者への知らせ（update）の時刻と、知らせのない最も長い間（分）。宣言（なければ知らせ）から数える。"""
    start = first(events, "declare")
    if start is None:
        start = first(events, "alert")
    ups = [e["t_min"] for e in events if e["kind"] == "update"]
    end = end if end is not None else first(events, "resolve")
    points = [start] + [u for u in ups if u <= end] + [end]
    return {"updates": ups, "max_gap": max(b - a for a, b in zip(points, points[1:]))}


def freelancing(events):
    """システムを変えた行動のうち、作業の担当（ops）が決まっていない、または担当でない人が行ったもの。"""
    ops, out = None, []
    for e in events:
        if e["kind"] == "declare":
            ops = e["roles"]["ops"]
        if e["kind"] in SYSTEM and e["who"] != ops:
            out.append((e["t_min"], e["who"], e["action"]))
    return out


def ineffective(events, metrics, window=5, drop=0.5):
    """システムを変えたあと window 分の失敗の割合が、前の window 分の drop 倍より下がらなかった行動。"""
    rate = {m["t_min"]: m["failed"] / m["requests"] for m in metrics}

    def avg(a, b):
        v = [rate[t] for t in range(a, b) if t in rate]
        return sum(v) / len(v) if v else 0

    out = []
    for e in events:
        if e["kind"] in SYSTEM:
            t = e["t_min"]
            before, after = avg(t - window, t), avg(t + 1, t + 1 + window)
            if before > 0 and after > before * drop:
                out.append((t, e["action"]))
    return out
