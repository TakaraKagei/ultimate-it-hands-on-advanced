"""A01-CLOUD-005-H2 の模範解答：請求の明細から、急に増えた日と原因を見つけ、月末を予想して、知らせるかを決める。"""

import csv
import statistics


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["quantity"] = float(r["quantity"])
        r["cost_yen"] = int(r["cost_yen"])
    return rows


def daily(rows, by=None):
    """{日付: 円}。by（列の名前）を渡すと {(日付, その列の値): 円}。"""
    out = {}
    for r in rows:
        k = r["date"] if by is None else (r["date"], r[by])
        out[k] = out.get(k, 0) + r["cost_yen"]
    return dict(sorted(out.items()))


def anomalies(series, window=7, k=1.5, min_yen=1000):
    """前の window 日の中央値の k 倍を超え、しかも min_yen 以上増えた日（前に window 日あるときだけ）。"""
    days = sorted(series)
    out = []
    for i in range(window, len(days)):
        base = statistics.median(series[d] for d in days[i - window:i])
        v = series[days[i]]
        if v > k * base and v - base >= min_yen:
            out.append(days[i])
    return out


def changes(rows, by="usage_type", window=7, k=2.0, min_yen=500):
    """列 by の値ごとに、前の window 日の中央値の k 倍を超え、min_yen 以上増えた最初の日。
    その日に明細がない値は 0 円として数える（新しく現れた費用も見つかる）。[(日, 値, 前の中央値, その日)] を日付・値の順に。"""
    days = sorted({r["date"] for r in rows})
    d = daily(rows, by)
    keys = sorted({k2 for (_, k2) in d})
    out = []
    for key in keys:
        vals = [d.get((day, key), 0) for day in days]
        for i in range(window, len(days)):
            base = statistics.median(vals[i - window:i])
            if vals[i] > k * base and vals[i] - base >= min_yen:
                out.append((days[i], key, round(base), vals[i]))
                break
    return sorted(out)


def contributors(rows, day, base_days, by="usage_type", n=3):
    """day の費用と base_days の平均の差が大きい順 [(値, 増えた円)]（増えたものだけ・整数）。"""
    d = daily(rows, by)
    keys = {k for (_, k) in d}
    out = []
    for k in keys:
        now = d.get((day, k), 0)
        base = sum(d.get((b, k), 0) for b in base_days) / len(base_days)
        if now - base > 0:
            out.append((k, round(now - base)))
    return sorted(out, key=lambda x: (-x[1], x[0]))[:n]


def forecast_month_end(series, days_in_month, recent=7):
    """今月の実績 + 最近 recent 日の平均 × 残りの日数（整数）。"""
    days = sorted(series)
    mtd = sum(series.values())
    avg = sum(series[d] for d in days[-recent:]) / min(recent, len(days))
    return round(mtd + avg * (days_in_month - len(days)))


def budget_alerts(actual, forecast, budget, alerts):
    """越えた知らせ [(種類, 割合)]。actual は実績、forecast は月末の予想。"""
    out = []
    for a in alerts:
        v = actual if a["type"] == "actual" else forecast
        if v >= budget * a["ratio"]:
            out.append((a["type"], a["ratio"]))
    return out


def untagged_share(rows, tag="tag_env"):
    """タグが空の費用の割合（小数 3 けた）。"""
    total = sum(r["cost_yen"] for r in rows)
    none = sum(r["cost_yen"] for r in rows if not r[tag])
    return round(none / total, 3)
