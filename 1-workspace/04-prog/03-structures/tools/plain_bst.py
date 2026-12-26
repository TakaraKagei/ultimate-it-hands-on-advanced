"""比べるための、つり合いをとらない二分探索木（深さを測るだけ）。"""


class Node:
    __slots__ = ("key", "left", "right")

    def __init__(self, key):
        self.key, self.left, self.right = key, None, None


class PlainBST:
    def __init__(self):
        self.root = None

    def insert(self, key):
        if self.root is None:
            self.root = Node(key)
            return
        n = self.root
        while True:
            if key == n.key:
                return
            side = "left" if key < n.key else "right"
            nxt = getattr(n, side)
            if nxt is None:
                setattr(n, side, Node(key))
                return
            n = nxt

    def height(self):
        best, stack = 0, [(self.root, 1)] if self.root else []
        while stack:
            n, d = stack.pop()
            best = max(best, d)
            stack += [(c, d + 1) for c in (n.left, n.right) if c]
        return best
