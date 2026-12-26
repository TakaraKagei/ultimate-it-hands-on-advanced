"""山田さんのランキングを直した版（R1 の答え合わせ用）。"""

import heapq
from collections import Counter, deque


def run(orders):
    counts, recent, seen = Counter(), deque(maxlen=1000), set()
    for o in orders:
        if o["id"] in seen:
            continue
        seen.add(o["id"])
        counts[(o["store"], o["code"])] += 1
        recent.append(o)
    return heapq.nlargest(10, counts.items(), key=lambda kv: kv[1])
