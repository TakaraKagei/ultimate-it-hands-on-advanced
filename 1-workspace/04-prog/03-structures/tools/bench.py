"""探し方を比べる。

    python3 tools/bench.py            # あなたの hashtable.py を使う
"""

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from make_orders import members  # noqa: E402
from hashtable import HashTable, bad_hash  # noqa: E402

codes = members(50000)
asks = codes[::7]


def run(name, build, find):
    s = build()
    t = time.perf_counter()
    for c in asks:
        find(s, c)
    us = (time.perf_counter() - t) / len(asks) * 1e6
    print(f"{name:<22} 1回 {us:8.2f} マイクロ秒")
    return s


run("list（前から探す）", lambda: list(codes), lambda s, c: s.index(c))
run("dict", lambda: {c: i for i, c in enumerate(codes)}, lambda s, c: s[c])
for fn in (hash, bad_hash):
    def build(fn=fn):
        h = HashTable(fn)
        for i, c in enumerate(codes):
            h[c] = i
        h.probes = 0
        return h
    h = run(f"HashTable({fn.__name__})", build, lambda s, c: s[c])
    print(f"{'':<22} のぞいた場所 平均 {h.probes / len(asks):.1f}")
