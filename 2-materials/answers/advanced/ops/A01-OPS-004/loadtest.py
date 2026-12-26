"""A01-OPS-004-H1 模範解答：負荷試験の記録をまとめ、限界とリトルの法則を確かめる。"""

import json
import math
from collections import defaultdict


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def pct(values, q):
    """最近傍の順位の方法。空なら None。"""
    s = sorted(values)
    return s[max(0, math.ceil(q * len(s)) - 1)] if s else None


def latency(r, base="intended"):
    """返事までの時間（ms）。base="intended" は送るはずだった時刻から、"sent" は実際に送った時刻から。"""
    return r["done_ms"] - r[f"{base}_ms"]


def steps(rows, sec):
    """開いた型の段ごとにまとめる。"""
    by = defaultdict(list)
    for r in rows:
        by[r["rate"]].append(r)
    out = []
    for rate in sorted(by):
        rs = by[rate]
        ok = [latency(r) for r in rs if r["status"] == 200]
        out.append({"rate": rate, "sent": len(rs), "ok": len(ok), "shed": sum(r["status"] == 503 for r in rs),
                    "failed": sum(r["status"] not in (200, 503) for r in rs), "throughput": round(len(ok) / sec, 1),
                    "p50": round(pct(ok, 0.5), 1), "p99": round(pct(ok, 0.99), 1)})
    return out


def capacity(step_list, slo_ms, max_shed_pct=0.0):
    """p99 が slo_ms 以下で、断った割合が max_shed_pct % 以下の、いちばん高い段の rate。なければ None。"""
    good = [s["rate"] for s in step_list if s["p99"] <= slo_ms and 100 * s["shed"] / s["sent"] <= max_shed_pct]
    return max(good) if good else None


def little(server_rows, t_from, t_to):
    """[t_from, t_to) に着いた、断られなかったリクエストで、L（中にいる数の平均）と λ・W を求める。"""
    rs = [r for r in server_rows if t_from <= r["arrive_ms"] < t_to and r["status"] != 503]
    dur = (t_to - t_from) / 1000
    lam = len(rs) / dur
    w = sum(r["end_ms"] - r["arrive_ms"] for r in rs) / len(rs)
    ev = sorted([(max(r["arrive_ms"], t_from), 1) for r in rs] + [(min(r["end_ms"], t_to), -1) for r in rs])
    area, cur, last = 0.0, 0, t_from
    for t, d in ev:
        area += cur * (t - last)
        cur, last = cur + d, t
    area += cur * (t_to - last)
    return {"lambda": round(lam, 2), "W_ms": round(w, 2), "L": round(area / (t_to - t_from), 3), "lambda_W": round(lam * w / 1000, 3)}


def utilization(server_rows, workers, t_from, t_to):
    """係が働いていた時間の割合（0〜1）。"""
    busy = sum(max(0.0, min(r["end_ms"], t_to) - max(r["start_ms"], t_from)) for r in server_rows if r["status"] != 503)
    return round(busy / (workers * (t_to - t_from)), 3)


def service_ms(server_rows):
    """断られなかったリクエストの、処理の時間の平均（ms）。"""
    rs = [r["end_ms"] - r["start_ms"] for r in server_rows if r["status"] != 503]
    return round(sum(rs) / len(rs), 2)
