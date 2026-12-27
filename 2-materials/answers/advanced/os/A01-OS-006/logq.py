"""A01-OS-006-H1 模範解答：JSON Lines のログを Python で調べる。"""

import json
import math
from collections import Counter, defaultdict


def read_records(paths):
    """(記録のリスト, 読めなかった行の数)。空の行は数えない。"""
    records, bad = [], 0
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    bad += 1
    return records, bad


def count_by(records, key, where=None):
    """where（関数）に合う記録を、key の値ごとに数える。"""
    return Counter(r[key] for r in records if where is None or where(r))


def percentile(values, q):
    """順位で決める百分位（nearest-rank）：小さい順に並べた ceil(q/100 × n) 番目。"""
    if not values:
        return None
    s = sorted(values)
    return s[max(0, math.ceil(q / 100 * len(s)) - 1)]


def percentile_by(records, group_key, value_key, q=95):
    groups = defaultdict(list)
    for r in records:
        groups[r[group_key]].append(r[value_key])
    return {k: percentile(v, q) for k, v in sorted(groups.items())}


def top_n(counter, n):
    """多い順。同じ数なら、キーの小さい順。"""
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
