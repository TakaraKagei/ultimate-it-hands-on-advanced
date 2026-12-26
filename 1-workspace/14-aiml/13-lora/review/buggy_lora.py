"""後輩の山田さんが書いた LoRA の層（A01-AIML-013-R1 で調べる対象）。

「LoRA を付けただけで、まだ学習していないのに、お店の文章の損失が 5.37 より大きくなる。
それに、学習したあと merge して配ると、答えが少し変わってしまう」とのこと。
"""

import numpy as np

from lm import Linear


class LoRALinear:
    def __init__(self, base, r, alpha=None, seed=0):
        rng = np.random.default_rng(seed)
        n_in, n_out = base.W.shape
        self.base, self.r, self.scale = base, r, (r if alpha is None else alpha) / r
        self.A = rng.normal(0, 1 / np.sqrt(n_in), (n_in, r))
        self.B = rng.normal(0, 1 / np.sqrt(r), (r, n_out))
        self.params, self.grads, self.trainable = [self.A, self.B], [np.zeros_like(self.A), np.zeros_like(self.B)], True

    def forward(self, x):
        self.x = x
        self.xA = x @ self.A
        return x @ self.base.W + self.base.b + self.scale * self.xA @ self.B

    def backward(self, g):
        gB = self.scale * self.xA.T @ g
        gBt = g @ self.B.T
        gA = self.scale * self.x.T @ gBt
        self.grads = [gA, gB]
        return g @ self.base.W.T + self.scale * gBt @ self.A.T

    def merge(self):
        out = Linear.__new__(Linear)
        out.W = self.base.W + self.A @ self.B
        out.b = self.base.b.copy()
        out.params, out.grads, out.trainable = [out.W, out.b], [np.zeros_like(out.W), np.zeros_like(out.b)], True
        return out
