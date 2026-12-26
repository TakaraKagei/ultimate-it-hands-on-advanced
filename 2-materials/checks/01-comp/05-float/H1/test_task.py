"""A01-COMP-005-H1 のチェック内容。"""

import math

from helpers import load


def test_1_ビットを開ける():
    F = load("fp")
    assert F.bits(1.0) == (0, 1023, 0), "1.0 は 符号0・指数部1023・仮数部0"
    assert F.bits(-2.0) == (1, 1024, 0)
    assert F.bits(1.5) == (0, 1023, 1 << 51), "1.5 ＝ 1.1（2進数）× 2の0乗"
    for x in (0.1, 3.14, -1e300, 5e-324, 1782864034.0):
        assert F.from_bits(*F.bits(x)) == x, f"from_bits(bits(x)) で元に戻そう：{x}"


def test_2_次の数との差():
    F = load("fp")
    for x in (1.0, 0.1, 1e6, 2.0 ** 52, 2.0 ** 53, 1.7976931348623155e308 / 2):
        assert F.ulp(x) == math.ulp(x), f"math.ulp と同じ値にしよう：{x}"
    assert F.ulp(2.0 ** 53) == 2.0, "2の53乗を超えると、整数も1つおきにしか表せない"


def plain(xs):
    s = 0.0
    for x in xs:
        s += x
    return s


def test_3_Kahanの総和():
    F = load("fp")
    xs = [0.1] * 100000
    assert plain(xs) != math.fsum(xs), "for 文で足すと、誤差が積もる"
    assert F.kahan_sum(xs) == math.fsum(xs), "Kahan の総和なら、0.1 を10万回足しても誤差が積もらない"
    small = [1.0] + [1e-16] * 1000
    assert plain(small) == 1.0, "for 文で足すと、小さな数は1回ずつ消える"
    assert abs(F.kahan_sum(small) - 1.0000000000001) < 1e-15, "Kahan の総和なら、小さな数の積み重ねが残る"
    assert F.kahan_sum([]) == 0.0


def test_4_桁落ち():
    F = load("fp")
    xs = [1.78e9 + d for d in (-30.0, -10.0, 0.0, 10.0, 30.0)] * 200
    assert abs(F.two_pass_var(xs) - 400.0) < 1e-6, "平均との差の2乗の平均（真の値は400）"
    assert abs(F.naive_var(xs) - 400.0) > 1.0, "（2乗の平均）−（平均の2乗）は、大きな数では桁落ちする"
    assert abs(F.naive_var([1.0, 2.0, 3.0, 4.0]) - 1.25) < 1e-12
