"""雑音を当てるニューラルネット（14章12。最初からあるファイル）。

点 x（(n, 2)）、時刻 t（(n,) の整数）、ラベル（(n,) の整数）を受け取り、
x に混ぜられた雑音 ε（(n, 2)）を当てます。14章03と同じ、全結合の層を重ねたものです。

    net = Net(T=200)
    eps = net.predict(x, t, labels)                    # 当てた雑音
    loss = net.train_step(x, t, labels, target, lr)    # 平均二乗誤差で1回学習し、損失を返す

ラベル：0 ＝ カップ、1 ＝ 豆、2（NONE）＝ 「指定なし」。
"""

import numpy as np

NONE = 2


def silu(z):
    return z / (1 + np.exp(-z))


def silu_grad(z):
    s = 1 / (1 + np.exp(-z))
    return s * (1 + z * (1 - s))


class Net:
    def __init__(self, T, hidden=128, n_labels=3, t_dim=16, seed=0):
        rng = np.random.default_rng(seed)
        self.T, self.n_labels, self.t_dim = T, n_labels, t_dim
        sizes = [2 + t_dim + n_labels, hidden, hidden, hidden, 2]
        self.W = [rng.normal(0, np.sqrt(2 / a), (a, b)) for a, b in zip(sizes[:-1], sizes[1:])]
        self.b = [np.zeros(b) for b in sizes[1:]]
        self.W[-1] *= 0.1
        self.m = [np.zeros_like(p) for p in self.W + self.b]
        self.v = [np.zeros_like(p) for p in self.W + self.b]
        self.steps = 0

    def features(self, x, t, labels):
        """点・時刻（sin と cos の並び）・ラベル（one-hot）を、横につなぐ。"""
        freqs = np.exp(np.linspace(0, np.log(50), self.t_dim // 2))
        ang = (np.asarray(t, dtype=float) / self.T)[:, None] * freqs[None, :]
        onehot = np.eye(self.n_labels)[np.asarray(labels)]
        return np.concatenate([x, np.sin(ang), np.cos(ang), onehot], axis=1)

    def _forward(self, x, t, labels):
        h = self.features(x, t, labels)
        cache = [h]
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            if i < len(self.W) - 1:
                cache.append(z)
                h = silu(z)
                cache.append(h)
            else:
                h = z
        return h, cache

    def predict(self, x, t, labels):
        return self._forward(x, t, labels)[0]

    def train_step(self, x, t, labels, target, lr=1e-3):
        out, cache = self._forward(x, t, labels)
        n = len(x)
        loss = float(np.mean((out - target) ** 2))
        g = 2 * (out - target) / (n * out.shape[1])
        gW, gb = [None] * len(self.W), [None] * len(self.b)
        for i in reversed(range(len(self.W))):
            h_in = cache[0] if i == 0 else cache[2 * i]
            gW[i] = h_in.T @ g
            gb[i] = g.sum(0)
            if i > 0:
                g = (g @ self.W[i].T) * silu_grad(cache[2 * i - 1])
        self.steps += 1
        params = self.W + self.b
        grads = gW + gb
        for j, (p, gr) in enumerate(zip(params, grads)):
            self.m[j] = 0.9 * self.m[j] + 0.1 * gr
            self.v[j] = 0.999 * self.v[j] + 0.001 * gr ** 2
            mh = self.m[j] / (1 - 0.9 ** self.steps)
            vh = self.v[j] / (1 - 0.999 ** self.steps)
            p -= lr * mh / (np.sqrt(vh) + 1e-8)
        return loss
