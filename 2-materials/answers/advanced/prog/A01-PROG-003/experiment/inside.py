"""コンテナの中で、データ構造を測る（exp_structures.py が呼ぶ）。"""

import heapq
import json
import random
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

ROOT = Path("/repo")
sys.path[:0] = [str(ROOT / "1-workspace/04-prog/03-structures/tools"), str(ROOT / "1-workspace/04-prog/03-structures/review"),
                str(ROOT / "2-materials/answers/advanced/prog/A01-PROG-003"), str(Path(__file__).parent)]
import heap_tree  # noqa: E402
import ranking  # noqa: E402
import ranking_fixed  # noqa: E402
from hashtable import HashTable, bad_hash  # noqa: E402
from make_orders import members, orders  # noqa: E402
from plain_bst import PlainBST  # noqa: E402


def best(fn, n=3):
    r = []
    for _ in range(n):
        t = time.perf_counter()
        out = fn()
        r.append(time.perf_counter() - t)
    return min(r), out


def main():
    res = {"python": sys.version.split()[0]}
    codes = members(50000)
    asks = codes[::7]

    # 1. 探し方
    look = {}
    lst = list(codes)
    look["list_us"] = round(best(lambda: [lst.index(c) for c in asks[:1000]])[0] / 1000 * 1e6, 2)
    d = {c: i for i, c in enumerate(codes)}
    look["dict_us"] = round(best(lambda: [d[c] for c in asks])[0] / len(asks) * 1e6, 3)
    for fn in (hash, bad_hash):
        h = HashTable(fn)
        t = time.perf_counter()
        for i, c in enumerate(codes):
            h[c] = i
        build = time.perf_counter() - t
        h.probes = 0
        sec, _ = best(lambda: [h[c] for c in asks], 1)
        look[fn.__name__] = {"build_s": round(build, 3), "us": round(sec / len(asks) * 1e6, 2),
                             "probes_avg": round(h.probes / len(asks), 2), "capacity": h.capacity}
    look["bad_hash_distinct"] = len({bad_hash(c) for c in codes})
    look["bad_hash_range"] = [min(map(bad_hash, codes)), max(map(bad_hash, codes))]
    look["hash_distinct_slots"] = len({hash(c) & (65536 * 2 - 1) for c in codes})
    res["lookup"] = look

    # 2. Python の dict で、ハッシュがぶつかると
    class Same:
        __slots__ = ("v",)

        def __init__(self, v):
            self.v = v

        def __eq__(self, o):
            return self.v == o.v

        def __hash__(self):
            return 42

    coll = {}
    for n in (1000, 2000, 4000, 8000):
        objs = [Same(i) for i in range(n)]
        coll[n] = round(best(lambda: {o: 1 for o in objs}, 1)[0], 3)
    res["dict_collide_s"] = coll

    # 3. ハッシュのランダム化
    seeds = {}
    for env in ("random", "random", "0", "0", "123"):
        out = subprocess.run([sys.executable, "-c", "print(hash('M00001'))"], env={"PYTHONHASHSEED": env},
                             capture_output=True, text=True).stdout.strip()
        seeds.setdefault(env, []).append(out)
    res["hashseed"] = seeds

    # 4. 上位10件
    rng = random.Random(1)
    big = [rng.random() for _ in range(1_000_000)]
    t_sort, a = best(lambda: sorted(big, reverse=True)[:10])
    t_nl, b = best(lambda: heapq.nlargest(10, big))
    t_mine, c = best(lambda: heap_tree.top_k(big, 10), 1)
    assert a == b == c
    res["topk_s"] = {"sorted": round(t_sort, 3), "nlargest": round(t_nl, 3), "top_k": round(t_mine, 3)}

    # 5. 木の深さ
    tree = {}
    for kind in ("sorted", "random"):
        keys = list(range(3000))
        if kind == "random":
            random.Random(2).shuffle(keys)
        p = PlainBST()
        t = time.perf_counter()
        for k in keys:
            p.insert(k)
        tp = time.perf_counter() - t
        tr = heap_tree.Treap()
        t = time.perf_counter()
        for k in keys:
            tr.insert(k)
        tt = time.perf_counter() - t
        tree[kind] = {"plain_height": p.height(), "plain_s": round(tp, 3), "treap_height": tr.height(),
                      "treap_s": round(tt, 3)}
    res["tree"] = tree

    # 6. 先頭から取り出す
    q = list(range(100000))
    dq = deque(q)
    res["pop0_s"] = round(best(lambda: [q.pop(0) for _ in range(len(q))] if q else None, 1)[0], 3)
    res["popleft_s"] = round(best(lambda: [dq.popleft() for _ in range(len(dq))], 1)[0], 3)

    # 7. 山田さんのランキング
    ords = orders(20000)
    ords += ords[:500]            # 同じ注文が2回届く
    t_y, ry = best(lambda: ranking.run(ords), 1)
    t_f, rf = best(lambda: ranking_fixed.run(ords))
    res["ranking"] = {"orders": len(ords), "yamada_s": round(t_y, 3), "fixed_s": round(t_f, 4), "same": ry == rf,
                      "keys": len({(o['store'], o['code']) for o in ords})}
    # 分けて測る：ハッシュだけ直す・並べ替えだけやめる
    keys = [ranking.ItemKey(o["store"], o["code"]) for o in ords]
    t, _ = best(lambda: {k: 1 for k in keys}, 1)
    t2, _ = best(lambda: {(k.store, k.code): 1 for k in keys}, 1)
    res["ranking"]["dict_itemkey_s"] = round(t, 3)
    res["ranking"]["dict_tuple_s"] = round(t2, 4)

    def seen_list():
        seen = []
        for o in ords:
            if o["id"] not in seen:
                seen.append(o["id"])

    def sort_each():
        c = {}
        for o in ords:
            k = (o["store"], o["code"])
            c[k] = c.get(k, 0) + 1
            sorted(c.items(), key=lambda kv: kv[1], reverse=True)[:10]
    res["ranking"]["seen_list_s"] = round(best(seen_list, 1)[0], 3)
    res["ranking"]["sort_each_s"] = round(best(sort_each, 1)[0], 3)
    print("JSON:" + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
