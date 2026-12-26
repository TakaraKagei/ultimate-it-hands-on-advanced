"""回帰の木と、勾配ブースティング（A01-AIML-001-H1 の模範解答）。"""

import numpy as np

from sales import Binner

LEAF = -1


def fit_tree(Xb, g, max_depth=3, min_leaf=20, n_bins=32):
    """区切りの番号 Xb（整数）で、g を当てる木を作る。

    ノードのリストを返す。1つのノードは [列, 区切り, 左の番号, 右の番号, 値]。
    葉は 列 ＝ LEAF。「Xb[:, 列] <= 区切り」なら左へ進む。
    """
    n, d = Xb.shape
    offset = np.arange(d) * n_bins
    nodes = []

    def build(idx, depth):
        k = len(nodes)
        nodes.append([LEAF, 0, 0, 0, float(g[idx].mean())])
        m = len(idx)
        if depth >= max_depth or m < 2 * min_leaf:
            return k
        key = (Xb[idx] + offset).ravel()
        sums = np.bincount(key, weights=np.repeat(g[idx], d), minlength=d * n_bins).reshape(d, n_bins)
        cnts = np.bincount(key, minlength=d * n_bins).reshape(d, n_bins)
        GL, NL = sums.cumsum(1), cnts.cumsum(1)
        G = g[idx].sum()
        GR, NR = G - GL, m - NL
        ok = (NL >= min_leaf) & (NR >= min_leaf)
        with np.errstate(divide="ignore", invalid="ignore"):
            gain = np.where(ok, GL ** 2 / NL + GR ** 2 / NR - G ** 2 / m, -np.inf)
        j, b = np.unravel_index(np.argmax(gain), gain.shape)
        if not gain[j, b] > 1e-9:
            return k
        left = idx[Xb[idx, j] <= b]
        right = idx[Xb[idx, j] > b]
        nodes[k][0], nodes[k][1] = int(j), int(b)
        nodes[k][2] = build(left, depth + 1)
        nodes[k][3] = build(right, depth + 1)
        return k

    build(np.arange(n), 0)
    return nodes


def predict_tree(nodes, Xb):
    out = np.empty(len(Xb))
    stack = [(0, np.arange(len(Xb)))]
    while stack:
        k, idx = stack.pop()
        j, b, left, right, value = nodes[k]
        if j == LEAF:
            out[idx] = value
            continue
        go = Xb[idx, j] <= b
        stack.append((left, idx[go]))
        stack.append((right, idx[~go]))
    return out


class GBDT:
    """勾配ブースティング：前の木たちの外れ（残差）を、次の木が少しずつ当てる。"""

    def __init__(self, n_trees=200, lr=0.1, max_depth=3, min_leaf=20, subsample=1.0, n_bins=32, seed=0):
        self.n_trees, self.lr, self.max_depth, self.min_leaf = n_trees, lr, max_depth, min_leaf
        self.subsample, self.n_bins, self.seed = subsample, n_bins, seed

    def fit(self, X, y):
        rng = np.random.default_rng(self.seed)
        self.binner = Binner(self.n_bins).fit(X)
        Xb = self.binner.transform(X)
        self.base = float(np.mean(y))
        F = np.full(len(y), self.base)
        self.trees = []
        for _ in range(self.n_trees):
            r = y - F
            idx = np.arange(len(y))
            if self.subsample < 1.0:
                idx = rng.choice(len(y), int(len(y) * self.subsample), replace=False)
            tree = fit_tree(Xb[idx], r[idx], self.max_depth, self.min_leaf, self.n_bins)
            F += self.lr * predict_tree(tree, Xb)
            self.trees.append(tree)
        return self

    def staged(self, X):
        """木を0本・1本・…・全部使ったときの予測を、(木の数 ＋ 1, 行数) で返す。"""
        Xb = self.binner.transform(X)
        out = np.empty((len(self.trees) + 1, len(X)))
        out[0] = self.base
        for t, tree in enumerate(self.trees):
            out[t + 1] = out[t] + self.lr * predict_tree(tree, Xb)
        return out

    def predict(self, X):
        return self.staged(X)[-1]
