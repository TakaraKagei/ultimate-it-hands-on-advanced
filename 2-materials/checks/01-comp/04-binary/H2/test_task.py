"""A01-COMP-004-H2 のチェック内容。"""

import os
import zlib

from helpers import load


def test_1_1ビットずつ():
    K = load("crc")
    for d in (b"", b"a", b"123456789", os.urandom(300)):
        assert K.crc32_bitwise(d) == zlib.crc32(d), f"zlib.crc32 と同じ値にしよう：{d[:10]!r}"
    assert K.crc32_bitwise(b"123456789") == 0xCBF43926
    a, b = b"hello ", b"world"
    assert K.crc32_bitwise(b, K.crc32_bitwise(a)) == zlib.crc32(a + b), "途中の値 crc から続けて計算できるようにしよう"


def test_2_表を使う():
    K = load("crc")
    t = K.make_table()
    assert len(t) == 256 and t[0] == 0 and t[1] == 0x77073096, "表の1番目は 0x77073096"
    for d in (b"", b"123456789", os.urandom(500)):
        assert K.crc32_table(d) == zlib.crc32(d)
    a, b = os.urandom(50), os.urandom(70)
    assert K.crc32_table(b, K.crc32_table(a)) == zlib.crc32(a + b)


def test_3_気づけるか():
    K = load("crc")
    assert K.sum8(b"\xff\x02") == 1
    d = b"KM-sale-0123"
    swapped = b"KM-sale-1023"
    assert K.detects(K.sum8, d, swapped) is False, "バイトを入れ替えても、合計は同じ"
    assert K.detects(zlib.crc32, d, swapped) is True
    assert K.detects(K.crc32_table, d, d) is False
