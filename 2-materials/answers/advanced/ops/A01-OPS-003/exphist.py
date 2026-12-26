"""A01-OPS-003-H2 模範解答：OpenTelemetry の指数ヒストグラム（底 2）を作る。

区切りの比 base = 2 ** (2 ** -scale)。バケツ index は (base**index, base**(index+1)] の値を数える。
"""

import math


def base(scale):
    return 2 ** (2 ** -scale)


def index(value, scale):
    """value（> 0）が入るバケツの番号。"""
    m, e = math.frexp(value)           # value = m * 2**e、0.5 <= m < 1
    if m == 0.5:                       # ちょうど 2**k：区切りの上の端に当たる
        k = e - 1
        return (k << scale) - 1 if scale >= 0 else (k - 1) >> -scale
    if scale <= 0:
        return (e - 1) >> -scale
    i = math.ceil(math.log2(value) * (1 << scale)) - 1
    lo = base(scale) ** i                # 計算の誤差を 1 つだけ直す
    if value <= lo:
        i -= 1
    elif value > lo * base(scale):
        i += 1
    return i


def bounds(i, scale):
    b = base(scale)
    return b ** i, b ** (i + 1)


class ExpHist:
    def __init__(self, max_size=160, max_scale=20):
        self.max_size, self.scale = max_size, max_scale
        self.counts = {}               # index → 数
        self.count = 0

    def _fits(self, lo, hi):
        return hi - lo + 1 <= self.max_size

    def downscale(self, by=1):
        """scale を by だけ下げる。隣のバケツ 2**by 個が 1 つにまとまる（誤差は増えない）。"""
        if by <= 0:
            return
        new = {}
        for i, c in self.counts.items():
            new[i >> by] = new.get(i >> by, 0) + c
        self.counts, self.scale = new, self.scale - by

    def record(self, value):
        i = index(value, self.scale)
        while self.counts and not self._fits(min(min(self.counts), i), max(max(self.counts), i)):
            self.downscale(1)
            i = index(value, self.scale)
        self.counts[i] = self.counts.get(i, 0) + 1
        self.count += 1

    def merge(self, other):
        """scale の小さいほうにそろえて足す。入りきらなければ、さらに下げる。"""
        o = ExpHist(other.max_size, other.scale)
        o.counts, o.count = dict(other.counts), other.count
        s = min(self.scale, o.scale)
        self.downscale(self.scale - s)
        o.downscale(o.scale - s)
        while True:
            keys = list(self.counts) + list(o.counts)
            if not keys or self._fits(min(keys), max(keys)):
                break
            self.downscale(1)
            o.downscale(1)
        for i, c in o.counts.items():
            self.counts[i] = self.counts.get(i, 0) + c
        self.count += o.count
        return self

    def quantile(self, q):
        """順位 ceil(q × 数) のバケツを見つけ、上下の端の真ん中を返す。"""
        rank = max(1, math.ceil(q * self.count))
        cum = 0
        for i in sorted(self.counts):
            cum += self.counts[i]
            if cum >= rank:
                lo, hi = bounds(i, self.scale)
                return (lo + hi) / 2
        return math.nan

    def buckets(self):
        return max(self.counts) - min(self.counts) + 1 if self.counts else 0


def max_relative_error(scale):
    """真ん中を返すときの、相対誤差の最大：(base − 1) / (base + 1)。"""
    b = base(scale)
    return (b - 1) / (b + 1)
