"""分岐予測のしくみを、小さく作る（A01-COMP-001-H2 の模範解答）。"""

import numpy as np


class TwoBit:
    """2ビットのカウンタ。0・1なら「分岐しない」、2・3なら「分岐する」と予測する。"""

    def __init__(self, state=2):
        self.state = state

    def predict(self):
        return self.state >= 2

    def update(self, taken):
        self.state = min(3, self.state + 1) if taken else max(0, self.state - 1)


class History:
    """直前の k 回の結果を覚え、その並びごとに別の2ビットのカウンタを使う。"""

    def __init__(self, k):
        self.k = k
        self.hist = 0
        self.table = [TwoBit() for _ in range(2 ** k)]

    def predict(self):
        return self.table[self.hist].predict()

    def update(self, taken):
        self.table[self.hist].update(taken)
        self.hist = ((self.hist << 1) | int(bool(taken))) & (2 ** self.k - 1)


def miss_rate(predictor, outcomes, warmup=0):
    """outcomes を順に予測させ、warmup 回目より後の、外れた割合を返す。"""
    miss = 0
    for i, t in enumerate(outcomes):
        if predictor.predict() != bool(t) and i >= warmup:
            miss += 1
        predictor.update(t)
    return miss / max(1, len(outcomes) - warmup)


def pattern(period, n, rng):
    """長さ period のランダムな型（True・False）を、n 個になるまでくり返す。"""
    pat = rng.random(period) < 0.5
    return np.resize(pat, n)
