"""CRC-32 を自分で作り、誤りの見つけやすさを比べる（A01-COMP-004-H2 の模範解答）。"""

POLY = 0xEDB88320   # CRC-32 の多項式を、ビットの並びを逆にしたもの


def crc32_bitwise(data, crc=0):
    """1ビットずつ計算する CRC-32。zlib.crc32(data, crc) と同じ値を返す。"""
    crc ^= 0xFFFFFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ POLY if crc & 1 else crc >> 1
    return crc ^ 0xFFFFFFFF


def make_table():
    """0〜255 の1バイトぶんを先に計算しておいた表（256個）。"""
    table = []
    for n in range(256):
        c = n
        for _ in range(8):
            c = (c >> 1) ^ POLY if c & 1 else c >> 1
        table.append(c)
    return table


TABLE = make_table()


def crc32_table(data, crc=0):
    """表を使って1バイトずつ計算する CRC-32。"""
    crc ^= 0xFFFFFFFF
    for b in data:
        crc = (crc >> 8) ^ TABLE[(crc ^ b) & 0xFF]
    return crc ^ 0xFFFFFFFF


def sum8(data):
    """全部のバイトを足して、256 で割った余り（簡単なチェックサム）。"""
    return sum(data) & 0xFF


def detects(check, data, broken):
    """チェックの関数 check で、data が broken に変わったことに気づけるか（値が変わるか）。"""
    return check(bytes(data)) != check(bytes(broken))
