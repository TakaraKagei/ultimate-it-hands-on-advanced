"""A01-OPS-002-H1 模範解答：スパンをつないでトレースにし、どこで時間がかかったかを調べる。"""

import json
import re
from collections import Counter, defaultdict

TP = re.compile(r"^([0-9a-f]{2})-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")


def parse_traceparent(value):
    """traceparent ヘッダーを読む。正しくなければ None。"""
    m = TP.match(value or "")
    if not m:
        return None
    ver, tid, pid, flags = m.groups()
    if ver != "00" or set(tid) == {"0"} or set(pid) == {"0"}:
        return None
    return {"trace_id": tid, "parent_id": pid, "sampled": int(flags, 16) & 1 == 1}


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def ms(span):
    return (span["end_ns"] - span["start_ns"]) / 1e6


def traces(spans):
    """trace_id ごとにスパンをまとめる。"""
    out = defaultdict(list)
    for s in spans:
        out[s["trace_id"]].append(s)
    return dict(out)


def root(trace):
    return next(s for s in trace if s["parent_id"] is None)


def children(trace):
    out = defaultdict(list)
    for s in trace:
        if s["parent_id"]:
            out[s["parent_id"]].append(s)
    return out


def self_time(trace):
    """span_id → 自分だけの時間（ms）。子が動いていた時間（重なりは 1 回）を引く。"""
    kids = children(trace)
    out = {}
    for s in trace:
        iv = sorted((max(c["start_ns"], s["start_ns"]), min(c["end_ns"], s["end_ns"])) for c in kids[s["span_id"]])
        covered, cur = 0, None
        for a, b in iv:
            if b <= a:
                continue
            if cur and a <= cur[1]:
                cur[1] = max(cur[1], b)
            else:
                if cur:
                    covered += cur[1] - cur[0]
                cur = [a, b]
        if cur:
            covered += cur[1] - cur[0]
        out[s["span_id"]] = (s["end_ns"] - s["start_ns"] - covered) / 1e6
    return out


def breakdown(trace):
    """サービスと名前ごとの、自分だけの時間の合計（ms）。大きい順。"""
    st = self_time(trace)
    acc = Counter()
    for s in trace:
        acc[(s["service"], s["name"])] += st[s["span_id"]]
    return [(k, round(v, 1)) for k, v in acc.most_common()]


def orphans(spans, entry="gateway"):
    """入口でないサービスから始まっているトレースの数（つなぎ忘れ）。{サービス: 数}"""
    return dict(Counter(s["service"] for s in spans if s["parent_id"] is None and s["service"] != entry))


def repeated(trace, min_count=5):
    """同じ親の下で、同じ名前の子が min_count 回以上 → [(親の名前, 子の名前, 回数)]"""
    by_id = {s["span_id"]: s for s in trace}
    c = Counter((s["parent_id"], s["name"]) for s in trace if s["parent_id"])
    return sorted(((by_id[p]["name"], n, k) for (p, n), k in c.items() if k >= min_count), key=lambda x: -x[2])


def slowest(spans, n=5, entry="gateway"):
    """入口のスパンが長い順に (trace_id, ms)。"""
    roots = [s for s in spans if s["parent_id"] is None and s["service"] == entry]
    roots.sort(key=ms, reverse=True)
    return [(s["trace_id"], round(ms(s), 1)) for s in roots[:n]]


def logs_for(logs, trace_id):
    return [g for g in logs if g.get("trace_id") == trace_id]
