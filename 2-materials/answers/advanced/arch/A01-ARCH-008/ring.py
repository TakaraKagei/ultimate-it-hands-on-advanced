"""A01-ARCH-008-H1 模範解答：余りで分ける方法と、一貫性ハッシュ（仮想ノード付き）。"""

import bisect
import hashlib


def h(s):
    """どのパソコンでも同じになるハッシュ（Python の hash() は起動ごとに変わるので使わない）。"""
    return int.from_bytes(hashlib.md5(str(s).encode()).digest()[:8], "big")


class ModHash:
    def __init__(self, nodes):
        self.nodes = list(nodes)

    def node_for(self, key):
        return self.nodes[h(key) % len(self.nodes)]


class Ring:
    """台ごとに vnodes 個の点を輪の上に置き、キーは時計回りで最初に出会う点の台へ。"""

    def __init__(self, nodes, vnodes=1):
        self.vnodes = vnodes
        self.points, self.owner = [], {}
        for n in nodes:
            self.add(n)

    def add(self, node):
        for i in range(self.vnodes):
            p = h(f"{node}#{i}")
            bisect.insort(self.points, p)
            self.owner[p] = node

    def remove(self, node):
        for i in range(self.vnodes):
            p = h(f"{node}#{i}")
            self.points.remove(p)
            del self.owner[p]

    def node_for(self, key):
        i = bisect.bisect_right(self.points, h(key)) % len(self.points)
        return self.owner[self.points[i]]


def moved(before, after, keys):
    """台の割り当てが変わったキーの割合。"""
    keys = list(keys)
    return sum(1 for k in keys if before.node_for(k) != after.node_for(k)) / len(keys)


def counts(sharder, keys):
    c = {}
    for k in keys:
        n = sharder.node_for(k)
        c[n] = c.get(n, 0) + 1
    return c


def imbalance(c):
    """いちばん多い台 ÷ 平均。1.0 なら完全にそろっている。"""
    v = list(c.values())
    return max(v) / (sum(v) / len(v))
