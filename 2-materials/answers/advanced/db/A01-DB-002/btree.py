"""B+木（データベースの索引の形）を作る（A01-DB-002-H1 の模範解答）。"""

from bisect import bisect_left, bisect_right


class Node:
    def __init__(self, leaf):
        self.leaf = leaf
        self.keys = []
        self.values = []     # 葉だけ：keys と同じ順の値
        self.children = []   # 内側の節だけ：len(keys) + 1 個
        self.next = None     # 葉だけ：右どなりの葉


class BPlusTree:
    def __init__(self, max_keys=4):
        if max_keys < 3:
            raise ValueError("max_keys は 3 以上")
        self.max_keys = max_keys
        self.root = Node(leaf=True)
        self.reads = 0
        self.splits = 0

    # ---- 探す
    def find_leaf(self, key):
        """key が入る（入っている）葉。根から葉まで、たどった節の数だけ reads を増やす。"""
        node = self.root
        self.reads += 1
        while not node.leaf:
            node = node.children[bisect_right(node.keys, key)]
            self.reads += 1
        return node

    def get(self, key):
        leaf = self.find_leaf(key)
        i = bisect_left(leaf.keys, key)
        if i < len(leaf.keys) and leaf.keys[i] == key:
            return leaf.values[i]
        return None

    def range(self, lo, hi):
        """lo <= key < hi の (key, value) を小さい順に。葉の右どなりをたどり、読んだ葉も reads に数える。"""
        leaf = self.find_leaf(lo)
        out = []
        i = bisect_left(leaf.keys, lo)
        while leaf is not None:
            while i < len(leaf.keys):
                if leaf.keys[i] >= hi:
                    return out
                out.append((leaf.keys[i], leaf.values[i]))
                i += 1
            leaf, i = leaf.next, 0
            if leaf is not None:
                self.reads += 1
        return out

    # ---- 入れる
    def split_point(self, n, at_end):
        """あふれた葉（n 個の鍵）を分けるとき、右の葉の始まりの位置。at_end：いちばん右の葉の最後に入れたか。"""
        return n // 2

    def insert(self, key, value):
        path = []
        node = self.root
        while not node.leaf:
            i = bisect_right(node.keys, key)
            path.append((node, i))
            node = node.children[i]
        i = bisect_left(node.keys, key)
        if i < len(node.keys) and node.keys[i] == key:
            node.values[i] = value
            return
        node.keys.insert(i, key)
        node.values.insert(i, value)
        if len(node.keys) <= self.max_keys:
            return
        at_end = node.next is None and i == len(node.keys) - 1
        p = self.split_point(len(node.keys), at_end)
        right = Node(leaf=True)
        right.keys, node.keys = node.keys[p:], node.keys[:p]
        right.values, node.values = node.values[p:], node.values[:p]
        right.next, node.next = node.next, right
        self.splits += 1
        self._push_up(path, node, right.keys[0], right)

    def _push_up(self, path, left, sep, right):
        while True:
            if not path:
                root = Node(leaf=False)
                root.keys = [sep]
                root.children = [left, right]
                self.root = root
                return
            parent, i = path.pop()
            parent.keys.insert(i, sep)
            parent.children.insert(i + 1, right)
            if len(parent.keys) <= self.max_keys:
                return
            p = len(parent.keys) // 2
            new = Node(leaf=False)
            sep = parent.keys[p]
            new.keys, parent.keys = parent.keys[p + 1:], parent.keys[:p]
            new.children, parent.children = parent.children[p + 1:], parent.children[:p + 1]
            self.splits += 1
            left, right = parent, new

    # ---- 形を見る
    def height(self):
        h, node = 1, self.root
        while not node.leaf:
            node, h = node.children[0], h + 1
        return h

    def leaves(self):
        node = self.root
        while not node.leaf:
            node = node.children[0]
        out = []
        while node is not None:
            out.append(list(node.keys))
            node = node.next
        return out

    def __len__(self):
        return sum(len(k) for k in self.leaves())

    def check(self):
        """決まりを確かめる。破れていれば AssertionError。"""
        depths = set()

        def visit(node, lo, hi, depth):
            assert node.keys == sorted(node.keys) and len(set(node.keys)) == len(node.keys), "節の中の鍵が並んでいない"
            assert len(node.keys) <= self.max_keys, "鍵が多すぎる"
            assert all((lo is None or k >= lo) and (hi is None or k < hi) for k in node.keys), "鍵が範囲の外"
            if node.leaf:
                assert len(node.values) == len(node.keys)
                depths.add(depth)
                return
            assert len(node.children) == len(node.keys) + 1 and node.keys, "子の数が合わない"
            bounds = [lo, *node.keys, hi]
            for j, c in enumerate(node.children):
                visit(c, bounds[j], bounds[j + 1], depth + 1)

        visit(self.root, None, None, 1)
        assert len(depths) == 1, "葉の深さがそろっていない"
        flat = [k for keys in self.leaves() for k in keys]
        assert flat == sorted(flat), "葉を右へたどると、鍵が並んでいない"
