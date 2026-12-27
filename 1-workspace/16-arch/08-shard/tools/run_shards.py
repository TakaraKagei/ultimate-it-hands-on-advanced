"""自分の ring.py・shard.py で試す。

1. 会員 10 万人を 4 台に分けていて、5 台目を足すと、何人のデータが動くか
2. 仮想ノードの数で、台ごとの人数がどれだけそろうか
3. 注文番号（増えていく番号）を、範囲で分ける・ハッシュで分ける
4. 限定ブレンドの在庫のキーに、書きこみの 30% が集まる

    python 16-arch/08-shard/tools/run_shards.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import ring  # noqa: E402
import shard  # noqa: E402

out = {}
users = [f"user-{i}" for i in range(100_000)]
n4 = ["db1", "db2", "db3", "db4"]
n5 = n4 + ["db5"]

print("== 1. 4 台 → 5 台にすると、動くデータ（理想は 1/5 = 20%）")
out["add"] = {}
for name, a, b in (("余り（hash % 台数）", ring.ModHash(n4), ring.ModHash(n5)),
                   ("一貫性ハッシュ（仮想ノード 1）", ring.Ring(n4, 1), ring.Ring(n5, 1)),
                   ("一貫性ハッシュ（仮想ノード 100）", ring.Ring(n4, 100), ring.Ring(n5, 100))):
    m = ring.moved(a, b, users)
    imb = ring.imbalance(ring.counts(b, users))
    out["add"][name] = {"moved": m, "imbalance": imb}
    print(f"  {name:<22} 動いた {100 * m:5.1f}%・5 台のときの偏り（最大 ÷ 平均）{imb:.2f}")

print("\n== 2. 仮想ノードの数と、5 台の偏り")
out["vnodes"] = {}
for v in (1, 10, 100, 1000):
    c = ring.counts(ring.Ring(n5, v), users)
    out["vnodes"][v] = {"imbalance": ring.imbalance(c), "counts": c}
    print(f"  仮想ノード {v:>4}：偏り {ring.imbalance(c):.2f}・いちばん多い台 {max(c.values()):,} 人・少ない台 {min(c.values()):,} 人")

print("\n== 3. 注文番号 1〜100 万を 4 台に。新しい注文 1 万件（100 万 1〜101 万）はどこへ？")
rs = shard.RangeShards([250_001, 500_001, 750_001], n4)
hs = shard.HashShards(n4)
new = range(1_000_001, 1_010_001)
out["orders"] = {"range": shard.write_load(rs, new), "hash": shard.write_load(hs, new),
                 "range_q": len(rs.nodes_for_range(400_000, 400_100)), "hash_q": len(hs.nodes_for_range(400_000, 400_100))}
print(f"  範囲で分ける：{out['orders']['range']}｜番号 40 万〜40 万 100 を探すのに聞く台 {out['orders']['range_q']}")
print(f"  ハッシュで分ける：{out['orders']['hash']}｜同じ探しものに聞く台 {out['orders']['hash_q']}")

print("\n== 4. 書きこみ 10 万件のうち 30% が「限定ブレンドの在庫」のキー")
rnd = random.Random(3)
writes = ["stock:limited-blend" if rnd.random() < 0.3 else f"stock:item-{rnd.randrange(2000)}" for _ in range(100_000)]
r = ring.Ring(n5, 100)
out["hot"] = {}
for n in (1, 4, 16):
    keys = [shard.salted(k, i, n) if k == "stock:limited-blend" else k for i, k in enumerate(writes)]
    c = ring.counts(r, keys)
    out["hot"][n] = {"imbalance": ring.imbalance(c), "counts": c, "reads": len(shard.salted_reads("stock:limited-blend", n))}
    print(f"  {n:>2} 個に散らす：偏り {ring.imbalance(c):.2f}・いちばん多い台 {max(c.values()):,} 件・在庫を読むのに {n} 回読む")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "shards.json").write_text(json.dumps(out, ensure_ascii=False))
