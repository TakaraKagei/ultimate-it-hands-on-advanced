"""A01-COMP-005-H2 のチェック内容。"""

from decimal import Decimal

from helpers import load


def test_1_税込み():
    M = load("money")
    assert M.tax_included(3835) == 4219, "4218.5 円は、四捨五入で 4219 円"
    assert M.tax_included(25) == 28 and M.tax_included(15) == 17
    assert M.tax_included(100, "0.08") == 108
    assert M.tax_included(Decimal("1000")) == 1100
    try:
        M.tax_included(100, 0.1)
    except TypeError:
        pass
    else:
        raise AssertionError("float の税率は TypeError にしよう（'0.1' のように文字列で渡す）")
    assert isinstance(M.tax_included(100), int)


def test_2_ポイント():
    M = load("money")
    a = [1440, 560, 480, 3360, 1140, 520, 1120, 1680, 760, 5040, 1120, 1140, 480, 520, 900, 1040, 3360, 760,
         1680, 1120, 5040, 560, 1120, 1140, 520]
    assert M.points(a) == 549, "float で足すと 548.999… になり、切り捨てで 548 になってしまう例"
    assert M.points([66, 67]) == 1, "（66＋67）× 0.015 ＝ 1.995 → 1"
    assert M.points([]) == 0
    assert M.points([1000], "0.01") == 10


def test_3_分ける():
    M = load("money")
    assert M.split(100, [1, 1, 1]) == [34, 33, 33], "端数が同じなら前から配る"
    assert M.split(1000, [3, 2, 5]) == [300, 200, 500]
    parts = M.split(10001, [7, 11, 13, 17])
    assert sum(parts) == 10001, "合計はちょうど total"
    assert parts == [1458, 2292, 2709, 3542], f"端数の大きい順に1円ずつ：{parts}"
