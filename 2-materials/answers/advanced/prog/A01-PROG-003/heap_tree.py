"""ヒープと、つり合いをとる木（A01-PROG-003-H2 の模範解答）。"""

import random


class MinHeap:
    def __init__(self, items=()):
        self.items = list(items)
        for i in range(len(self.items) // 2 - 1, -1, -1):
            self._down(i)

    def __len__(self):
        return len(self.items)

    def peek(self):
        if not self.items:
            raise IndexError("空")
        return self.items[0]

    def push(self, x):
        a = self.items
        a.append(x)
        i = len(a) - 1
        while i > 0:
            p = (i - 1) // 2
            if a[i] < a[p]:
                a[i], a[p] = a[p], a[i]
                i = p
            else:
                break

    def pop(self):
        a = self.items
        if not a:
            raise IndexError("空")
        last = a.pop()
        if not a:
            return last
        top, a[0] = a[0], last
        self._down(0)
        return top

    def _down(self, i):
        a, n = self.items, len(self.items)
        while True:
            small = i
            for c in (2 * i + 1, 2 * i + 2):
                if c < n and a[c] < a[small]:
                    small = c
            if small == i:
                return
            a[i], a[small] = a[small], a[i]
            i = small


def top_k(iterable, k, key=lambda x: x):
    """大きい順に k 個。sorted(iterable, key=key, reverse=True)[:k] と同じ結果。"""
    if k <= 0:
        return []
    h = MinHeap()
    for i, x in enumerate(iterable):
        e = (key(x), -i, x)
        if len(h) < k:
            h.push(e)
        elif e[:2] > h.peek()[:2]:
            h.pop()
            h.push(e)
    out = []
    while h:
        out.append(h.pop())
    return [x for _, _, x in reversed(out)]


class _Node:
    __slots__ = ("key", "prio", "left", "right")

    def __init__(self, key, prio):
        self.key, self.prio, self.left, self.right = key, prio, None, None


class Treap:
    """キーでは二分探索木、優先度（乱数）ではヒープになる木。"""

    def __init__(self, seed=0):
        self._rng = random.Random(seed)
        self._root = None
        self._n = 0

    def __len__(self):
        return self._n

    def insert(self, key):
        self._root, added = self._insert(self._root, key)
        self._n += added

    def _insert(self, n, key):
        if n is None:
            return _Node(key, self._rng.random()), 1
        if key == n.key:
            return n, 0
        if key < n.key:
            n.left, added = self._insert(n.left, key)
            if n.left.prio > n.prio:
                n = self._rot_right(n)
        else:
            n.right, added = self._insert(n.right, key)
            if n.right.prio > n.prio:
                n = self._rot_left(n)
        return n, added

    @staticmethod
    def _rot_right(n):
        l = n.left
        n.left, l.right = l.right, n
        return l

    @staticmethod
    def _rot_left(n):
        r = n.right
        n.right, r.left = r.left, n
        return r

    def __contains__(self, key):
        n = self._root
        while n:
            if key == n.key:
                return True
            n = n.left if key < n.key else n.right
        return False

    def range(self, lo, hi):
        out = []

        def walk(n):
            if n is None:
                return
            if lo < n.key:
                walk(n.left)
            if lo <= n.key < hi:
                out.append(n.key)
            if n.key < hi:
                walk(n.right)
        walk(self._root)
        return out

    def height(self):
        def h(n):
            return 0 if n is None else 1 + max(h(n.left), h(n.right))
        return h(self._root)
