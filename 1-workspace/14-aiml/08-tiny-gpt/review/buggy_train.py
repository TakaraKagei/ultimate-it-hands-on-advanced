"""後輩の山田さんが書いた、学習と文を作るコード（A01-AIML-008-R1 で調べる対象）。

「損失はすぐ0近くまで下がって、すごく賢くなったはず。なのに、作った文は同じトークンのくり返し。
あと、長めに作らせるとエラーで止まる」とのこと。gpt.py は、あなたが作ったものを使う。
"""

import numpy as np

import gpt
from tensor import Tensor  # noqa: F401


def get_batch(data, ctx, batch, rng):
    starts = rng.integers(0, len(data) - ctx, batch)
    x = np.stack([data[s:s + ctx] for s in starts])
    y = np.stack([data[s:s + ctx] for s in starts])
    return x, y


class Adam:
    def __init__(self, params, lr=3e-3, betas=(0.9, 0.99), eps=1e-8):
        self.params, self.lr, self.betas, self.eps, self.t = params, lr, betas, eps, 0
        self.m = {k: np.zeros_like(p.data) for k, p in params.items()}
        self.v = {k: np.zeros_like(p.data) for k, p in params.items()}

    def zero_grad(self):
        for p in self.params.values():
            p.grad[...] = 0.0

    def step(self):
        self.t += 1
        b1, b2 = self.betas
        for k, p in self.params.items():
            self.m[k] = b1 * self.m[k] + (1 - b1) * p.grad
            self.v[k] = b2 * self.v[k] + (1 - b2) * p.grad**2
            p.data -= self.lr * (self.m[k] / (1 - b1**self.t)) / (np.sqrt(self.v[k] / (1 - b2**self.t)) + self.eps)


def train(data, cfg, *, steps, batch=32, lr=3e-3, seed=0):
    rng = np.random.default_rng(seed)
    P = gpt.init(cfg, seed)
    opt = Adam(P, lr)
    losses = []
    for _ in range(steps):
        x, y = get_batch(data, cfg["ctx"], batch, rng)
        opt.zero_grad()
        L = gpt.loss(P, cfg, x, y)
        L.backward()
        opt.step()
        losses.append(float(L.data))
    return P, losses


def generate(P, cfg, ids, n, rng):
    ids = list(ids)
    for _ in range(n):
        logits, _ = gpt.forward(P, cfg, np.array([ids]))
        z = logits.data[0, -1]
        p = np.exp(z - z.max())
        ids.append(int(rng.choice(len(p), p=p / p.sum())))
    return ids
