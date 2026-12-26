"""A01-OPS-003-H1 模範解答：区切りの決まったヒストグラムで分位点を見積もる（Prometheus の histogram_quantile と同じ考え）。"""

import math
import re

LINE = re.compile(r'^(\w+)\{([^}]*)\}\s+(\S+)$')


def parse_metrics(text, name):
    """Prometheus の書き方を読む → {"buckets": [(le, 累積)], "count", "sum", "quantiles": {q: 値}}"""
    out = {"buckets": [], "count": None, "sum": None, "quantiles": {}}
    for line in text.splitlines():
        m = LINE.match(line.strip())
        if not m:
            continue
        metric, labels, val = m.groups()
        lab = dict(re.findall(r'(\w+)="([^"]*)"', labels))
        v = float(val)
        if metric == f"{name}_bucket":
            out["buckets"].append((math.inf if lab["le"] == "+Inf" else float(lab["le"]), int(v)))
        elif metric == f"{name}_count":
            out["count"] = int(v)
        elif metric == f"{name}_sum":
            out["sum"] = v
        elif metric == name and "quantile" in lab:
            out["quantiles"][float(lab["quantile"])] = v
    out["buckets"].sort()
    return out


def from_values(values, bounds):
    """値のリストから、累積のバケツ [(le, 累積)] を作る。最後に +Inf を足す。"""
    edges = sorted(bounds) + [math.inf]
    return [(b, sum(1 for v in values if v <= b)) for b in edges]


def merge(*bucket_lists):
    """同じ区切りのバケツを足す。区切りが違えばエラー。"""
    edges = [b for b, _ in bucket_lists[0]]
    for bl in bucket_lists[1:]:
        if [b for b, _ in bl] != edges:
            raise ValueError("区切りが違うヒストグラムは、そのまま足せない")
    return [(b, sum(bl[i][1] for bl in bucket_lists)) for i, b in enumerate(edges)]


def quantile(q, buckets):
    """histogram_quantile と同じ見積もり。バケツの中は均等と考えて直線で補う。
    いちばん下のバケツの下の端は 0。いちばん上（+Inf）に入ったら、2 番目に上の区切りを返す。"""
    total = buckets[-1][1]
    if total == 0:
        return math.nan
    rank = q * total
    prev_b, prev_c = 0.0, 0
    for i, (b, c) in enumerate(buckets):
        if c >= rank:
            if b == math.inf:
                return buckets[i - 1][0]
            if c == prev_c:
                return b
            return prev_b + (b - prev_b) * (rank - prev_c) / (c - prev_c)
        prev_b, prev_c = b, c
    return buckets[-2][0]


def exact_quantile(values, q):
    """最近傍の順位の方法。"""
    s = sorted(values)
    return s[max(0, math.ceil(q * len(s)) - 1)]


def fraction_le(buckets, threshold):
    """threshold 以下の割合 → (値, ちょうど区切りか)。区切りでなければ直線で見積もる。"""
    total = buckets[-1][1]
    prev_b, prev_c = 0.0, 0
    for b, c in buckets:
        if b == threshold:
            return c / total, True
        if b > threshold:
            est = prev_c + (c - prev_c) * (threshold - prev_b) / (b - prev_b) if b != math.inf else prev_c
            return est / total, False
        prev_b, prev_c = b, c
    return 1.0, False
