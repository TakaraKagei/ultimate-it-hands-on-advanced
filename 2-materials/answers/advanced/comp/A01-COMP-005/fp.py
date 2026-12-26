"""浮動小数点数の中を開けて、足し算の誤差を減らす（A01-COMP-005-H1 の模範解答）。"""

import struct


def bits(x):
    """float x の (符号, 指数部, 仮数部) を整数で返す。指数部は11ビット、仮数部は52ビット。"""
    (u,) = struct.unpack(">Q", struct.pack(">d", x))
    return u >> 63, (u >> 52) & 0x7FF, u & ((1 << 52) - 1)


def from_bits(sign, exponent, fraction):
    """bits の逆。3つの整数から float を作る。"""
    u = (sign << 63) | (exponent << 52) | fraction
    return struct.unpack(">d", struct.pack(">Q", u))[0]


def ulp(x):
    """x（0以上の有限の数）と、その次に大きい float との差。"""
    s, e, f = bits(x)
    if f == (1 << 52) - 1:
        nxt = from_bits(s, e + 1, 0)
    else:
        nxt = from_bits(s, e, f + 1)
    return nxt - x


def kahan_sum(xs):
    """Kahan の総和。足し算で落ちた分（c）を覚えておき、次の足し算で戻す。"""
    s = 0.0
    c = 0.0
    for x in xs:
        y = x - c
        t = s + y
        c = (t - s) - y
        s = t
    return s


def naive_var(xs):
    """（2乗の平均）−（平均の2乗）で分散を求める。桁落ちしやすい。"""
    n = len(xs)
    m = sum(xs) / n
    m2 = sum(x * x for x in xs) / n
    return m2 - m * m


def two_pass_var(xs):
    """先に平均を求め、平均との差の2乗の平均で分散を求める。"""
    n = len(xs)
    m = sum(xs) / n
    return sum((x - m) ** 2 for x in xs) / n
