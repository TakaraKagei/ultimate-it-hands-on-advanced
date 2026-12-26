"""仕様書の5つの例（山田さんのテスト）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from billing_yamada import calc_invoice  # noqa: E402


def pick(r):
    return r["subtotal"], r["discount"], r["tax"], r["total"]


def test_normal():
    assert pick(calc_invoice("member=M1;items=coffee*2;at=2026-12-23T10:00")) == (900, 0, 90, 990)


def test_gold():
    assert pick(calc_invoice("member=M1;rank=gold;items=cake;at=2026-12-23T10:00")) == (480, 48, 43, 475)


def test_lunch():
    assert pick(calc_invoice("member=M1;items=latte;coupon=LUNCH;at=2026-12-23T12:00")) == (520, 100, 42, 462)


def test_half():
    assert pick(calc_invoice("member=M1;items=sandwich,tea;coupon=HALF;at=2026-12-23T10:00")) == (1080, 340, 74, 814)


def test_no_member():
    try:
        calc_invoice("items=coffee;at=2026-12-23T10:00")
    except ValueError:
        return
    raise AssertionError
