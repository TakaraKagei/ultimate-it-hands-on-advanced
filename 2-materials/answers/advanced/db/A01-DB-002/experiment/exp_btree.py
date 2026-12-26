"""ホストで動かす：自分で作った B+木の形と、入れる順の違いを測り、PostgreSQL の本物と並べて btree.json に書く。"""

import json
import math
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace" / "07-db"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(WS))
sys.path.insert(0, str(WS / "02-btree" / "tools"))
from btree import BPlusTree  # noqa: E402
from fill import RightHeavyTree, build, lru_misses, orders, utilization  # noqa: E402

res = {}
N = 1_000_000
keys = list(range(N))
random.Random(0).shuffle(keys)

# 1. 1つの節に入る鍵の数と、高さ・検索で読む節の数（100万件）
shape = {}
for m in (4, 16, 64, 256):
    t = BPlusTree(m)
    t0 = time.perf_counter()
    for k in keys:
        t.insert(k, None)
    sec = time.perf_counter() - t0
    t.reads = 0
    probes = keys[:2000]
    for k in probes:
        t.get(k)
    shape[m] = {"height": t.height(), "reads_per_get": t.reads / len(probes), "leaves": len(t.leaves()),
                "build_sec": round(sec, 1), "log2": round(math.log2(N), 1)}
    print(m, shape[m])
res["shape_1m"] = shape

# 2. 範囲：1,000件を取り出すとき
t = BPlusTree(64)
for k in keys:
    t.insert(k, None)
t.reads = 0
got = t.range(500000, 501000)
res["range_1000"] = {"rows": len(got), "reads": t.reads, "height": t.height(),
                     "reads_if_each_from_root": len(got) * t.height()}

# 3. 入れる順と詰まり具合（10万件、max_keys 64）
fill = {}
for name, ks in orders(100000).items():
    for cls in (BPlusTree, RightHeavyTree):
        tr = build(ks, 64, cls)
        fill[f"{name}/{cls.__name__}"] = {"utilization": round(utilization(tr), 3), "leaves": len(tr.leaves())}
res["fill_100k"] = fill

# 4. 覚えておける葉が 100 枚のときの読みこみ（20万件）
lru = {}
for name in ("sequential", "random"):
    m, tr = lru_misses(orders(200000)[name], 64, 100)
    lru[name] = {"misses": m, "leaves": len(tr.leaves()), "per_insert": round(m / 200000, 3)}
res["lru_200k_cache100"] = lru

# 5. PostgreSQL の本物
import pg_keys  # noqa: E402
pg_keys.main()
res["postgres"] = json.loads((WS / "02-btree" / "out" / "pg_keys.json").read_text())
from pg import sql  # noqa: E402
res["postgres"]["version"] = sql("show server_version")

(HERE / "btree.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps({k: v for k, v in res.items() if k != "shape_1m"}, ensure_ascii=False, indent=1))
