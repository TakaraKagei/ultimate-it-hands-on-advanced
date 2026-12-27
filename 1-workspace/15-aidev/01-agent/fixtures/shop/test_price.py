import pytest

from price import with_tax


@pytest.mark.parametrize("yen, eat_in, takeout", [(420, 462, 453), (480, 528, 518), (550, 605, 594)])
def test_with_tax(yen, eat_in, takeout):
    assert with_tax(yen) == eat_in
    assert with_tax(yen, takeout=True) == takeout


@pytest.mark.parametrize("n", range(300))
def test_many_menus(n):
    print(f"メニュー {n:03d} の値段を確かめました：{with_tax(100 + n)} 円")
    assert with_tax(100 + n) >= 100 + n
