"""固定した重みに、小さな差分 A・B だけを足して学ぶ層（A01-AIML-013-H1 の模範解答）。"""

import numpy as np

from lm import Linear


class LoRALinear:
    """出力 ＝ x @ W ＋ b ＋ scale × (x @ A) @ B。W と b は固定し、A（入力 × r）と B（r × 出力）だけを学ぶ。"""

    def __init__(self, base, r, alpha=None, seed=0):
        rng = np.random.default_rng(seed)
        n_in, n_out = base.W.shape
        self.base, self.r, self.scale = base, r, (r if alpha is None else alpha) / r
        self.A = rng.normal(0, 1 / np.sqrt(n_in), (n_in, r))
        self.B = np.zeros((r, n_out))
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
        """差分を重みに足しこんだ、ふつうの Linear を返す（元の base は変えない）。"""
        out = Linear.__new__(Linear)
        out.W = self.base.W + self.scale * self.A @ self.B
        out.b = self.base.b.copy()
        out.params, out.grads, out.trainable = [out.W, out.b], [np.zeros_like(out.W), np.zeros_like(out.b)], True
        return out
