"""A01-DEVOPS-001-H2 の模範解答：要求の記録から、カナリア（新しい版）と、それ以外（比べる相手）を比べて判定する。

行は [時刻（秒）, お客さん, 版, 状態コード, 応答時間（ミリ秒）]。
"""

import json
import math


def load(path, run):
    return json.loads(open(path, encoding="utf-8").read())["runs"][run]["rows"]


def pct(values, p):
    """p パーセンタイル（並べて、位置 ceil(p/100 × 件数) − 1 の値）。空なら None。"""
    if not values:
        return None
    v = sorted(values)
    return v[max(0, math.ceil(p / 100 * len(v)) - 1)]


def stats(rows, version, t_from=0.0, t_to=math.inf):
    """その版の、t_from 以上 t_to 未満の要求：件数・失敗・失敗の割合（4 けた）・p50・p95。"""
    rs = [r for r in rows if r[2] == version and t_from <= r[0] < t_to]
    n = len(rs)
    err = sum(r[3] >= 500 or r[3] == 0 for r in rs)
    lat = [r[4] for r in rs]
    return {"n": n, "errors": err, "rate": round(err / n, 4) if n else None, "p50": pct(lat, 50), "p95": pct(lat, 95)}


def z_score(e1, n1, e2, n2):
    """2つの割合の差の z（合わせた割合で標準誤差を出す）。差がないとき・割合が 0 か 1 のときは 0.0。小数 2 けた。"""
    if n1 == 0 or n2 == 0:
        return 0.0
    p = (e1 + e2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 0.0 if se == 0 else round((e1 / n1 - e2 / n2) / se, 2)


def judge(canary, control, min_n=20, z_max=3.0, latency_ratio=1.25):
    """("wait"|"fail"|"pass", 理由)。
    件数が min_n に足りなければ wait。失敗の割合が多く z > z_max なら fail（errors）。
    p95 が相手の latency_ratio 倍を超えたら fail（latency）。どちらでもなければ pass。"""
    if canary["n"] < min_n or control["n"] < min_n:
        return ("wait", "samples")
    if z_score(canary["errors"], canary["n"], control["errors"], control["n"]) > z_max:
        return ("fail", "errors")
    if canary["p95"] > control["p95"] * latency_ratio:
        return ("fail", "latency")
    return ("pass", "ok")


def auto_canary(rows, new="v2", old="v1", every=1.0, **kw):
    """最初に new が現れた時刻から every 秒ごとに、それまでの全部で判定し、最初に fail した時刻で止める。
    {"stopped_at": 秒 か None, "reason", "failed_requests": 止めるまでに new で失敗した数,
     "failed_users": その人数, "total_failed": 止めなかった場合の new の失敗の数}"""
    start = min(r[0] for r in rows if r[2] == new)
    end = max(r[0] for r in rows)
    t = start + every
    bad = lambda r: r[2] == new and (r[3] >= 500 or r[3] == 0)
    total = sum(bad(r) for r in rows)
    while t <= end + every:
        v = judge(stats(rows, new, start, t), stats(rows, old, start, t), **kw)
        if v[0] == "fail":
            hit = [r for r in rows if bad(r) and r[0] < t]
            return {"stopped_at": round(t, 2), "reason": v[1], "failed_requests": len(hit),
                    "failed_users": len({r[1] for r in hit}), "total_failed": total}
        t += every
    return {"stopped_at": None, "reason": None, "failed_requests": total,
            "failed_users": len({r[1] for r in rows if bad(r)}), "total_failed": total}


def sticky(rows, new="v2"):
    """一度 new に入ったお客さんが、あとで古い版に戻ったことがあるか（戻った人数）。"""
    seen, back = set(), set()
    for r in sorted(rows):
        if r[2] == new:
            seen.add(r[1])
        elif r[1] in seen:
            back.add(r[1])
    return len(back)
