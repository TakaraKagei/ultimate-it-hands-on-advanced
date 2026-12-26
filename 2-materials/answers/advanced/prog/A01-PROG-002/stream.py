"""少しずつ読んで集計する（A01-PROG-002-H2 の模範解答）。"""

import json
import math
from collections import Counter
from pathlib import Path


class Bad:
    """読めなかった行を数える。"""

    def __init__(self):
        self.count = 0


def iter_rows(lines, bad=None):
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
            yield d["store"], d["path"], int(d["ms"])
        except (ValueError, KeyError, TypeError):
            if bad is not None:
                bad.count += 1


class Hist:
    """0〜5000ミリ秒の整数を、値ごとに数える（どれだけ来ても大きさは同じ）。"""

    def __init__(self, top=5000):
        self.top = top
        self.c = [0] * (top + 1)
        self.n = 0

    def add(self, v):
        self.c[min(max(v, 0), self.top)] += 1
        self.n += 1

    def quantile(self, q):
        if not self.n:
            raise ValueError("値がない")
        rank = math.ceil(q * self.n)
        acc = 0
        for v, k in enumerate(self.c):
            acc += k
            if acc >= rank:
                return v
        return self.top


def summarize(rows):
    hists, paths = {}, Counter()
    for store, path, ms in rows:
        h = hists.get(store)
        if h is None:
            h = hists[store] = Hist()
        h.add(ms)
        paths[path] += 1
    return {s: (h.n, h.quantile(0.95)) for s, h in sorted(hists.items())}, paths


def main(path=Path(__file__).resolve().parent / "out/access.jsonl"):
    bad = Bad()
    with open(path, encoding="utf-8") as f:
        result, paths = summarize(iter_rows(f, bad))
    print("店", "件数", "p95(ms)")
    for s, (n, p) in list(result.items())[:5]:
        print(s, n, p)
    print("よく使われる道：", paths.most_common(3), "読めない行：", bad.count)
    return result
