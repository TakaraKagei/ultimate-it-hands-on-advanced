"""A01-ARCH-008-H2 模範解答：範囲で分ける・ハッシュで分ける・人気のキーを散らす。H1 の ring.py を使う。"""

import bisect

from ring import h


class RangeShards:
    """bounds = [b1, b2, ...]：キー < b1 は 0 番、b1 ≤ キー < b2 は 1 番、…、最後の境目以上は最後の台。"""

    def __init__(self, bounds, nodes):
        assert len(nodes) == len(bounds) + 1
        self.bounds, self.nodes = list(bounds), list(nodes)

    def node_for(self, key):
        return self.nodes[bisect.bisect_right(self.bounds, key)]

    def nodes_for_range(self, lo, hi):
        """lo ≤ キー ≤ hi を探すのに聞く台。"""
        return self.nodes[bisect.bisect_right(self.bounds, lo): bisect.bisect_right(self.bounds, hi) + 1]


class HashShards:
    def __init__(self, nodes):
        self.nodes = list(nodes)

    def node_for(self, key):
        return self.nodes[h(key) % len(self.nodes)]

    def nodes_for_range(self, lo, hi):
        return list(self.nodes)          # どこにあるか分からないので、全部に聞く


def write_load(sharder, keys):
    """書きこみのキーを並べたとき、台ごとの数（書きこみの来ない台も 0 で入れる）。"""
    c = {n: 0 for n in sharder.nodes}
    for k in keys:
        c[sharder.node_for(k)] += 1
    return c


def salted(key, i, n):
    """人気のキーを n 個に散らす。i 番目の書きこみは key#(i % n) へ。"""
    return f"{key}#{i % n}"


def salted_reads(key, n):
    """散らしたキーを読むときは、n 個全部を読んで足す。"""
    return [f"{key}#{j}" for j in range(n)]
