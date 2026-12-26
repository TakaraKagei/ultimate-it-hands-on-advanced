"""入れる順と、葉の詰まり具合・読みこみ（A01-DB-002-H2 の模範解答）。"""

import random
from collections import OrderedDict

from btree import BPlusTree


class RightHeavyTree(BPlusTree):
    """いちばん右の葉の最後に入れてあふれたときは、左の葉を満杯のまま残す。"""

    def split_point(self, n, at_end):
        return n - 1 if at_end else n // 2


def utilization(tree):
    """葉の鍵の数の合計 ÷（葉の数 × max_keys）。"""
    leaves = tree.leaves()
    return sum(len(k) for k in leaves) / (len(leaves) * tree.max_keys)


def build(keys, max_keys, cls=BPlusTree):
    t = cls(max_keys)
    for k in keys:
        t.insert(k, None)
    return t


def lru_misses(keys, max_keys, cache_pages, cls=BPlusTree):
    """keys を順に入れる。入れる前に入る葉を探し、葉を cache_pages 枚まで覚える（古いものから忘れる）。

    覚えていない葉だったら1回の「読みこみ」と数える。(読みこみの回数, 木) を返す。
    """
    t = cls(max_keys)
    cache = OrderedDict()
    misses = 0
    for k in keys:
        leaf = id(t.find_leaf(k))
        if leaf in cache:
            cache.move_to_end(leaf)
        else:
            misses += 1
            cache[leaf] = True
            if len(cache) > cache_pages:
                cache.popitem(last=False)
        t.insert(k, None)
    return misses, t


def orders(n, seed=0):
    """入れる順：sequential（1, 2, …）・random（混ぜた順）・reverse（大きいほうから）。"""
    rng = random.Random(seed)
    shuffled = list(range(n))
    rng.shuffle(shuffled)
    return {"sequential": list(range(n)), "random": shuffled, "reverse": list(range(n - 1, -1, -1))}
