"""A01-NET-004-H1 のチェック内容。curl-client.bin は、curl 8.14 が HTTP/2（h2c）で最初に送った、本物のバイト列。"""

import struct
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent
CURL = (HERE.parent / "curl-client.bin").read_bytes()


def test_1_curlの最初のバイト列を読む():
    F = load("h2frames")
    assert CURL.startswith(F.PREFACE) and len(F.PREFACE) == 24
    frames, rest = F.read_frames(CURL[24:])
    assert rest == b""
    assert [(t, fl, s) for t, fl, s, _ in frames] == [(4, 0, 0), (8, 0, 0), (1, 0x05, 1)], "SETTINGS・WINDOW_UPDATE・HEADERS"
    assert F.parse_settings(frames[0][3]) == {3: 100, 4: 65536, 2: 0}
    assert F.parse_window_update(frames[1][3]) == 1048510465
    hb = frames[2][3]
    assert len(hb) == 39
    assert hb[0] & 0x80 and F.decode_int(hb, 0, 7) == (2, 1), "0x82 は静的表の2番（:method GET）"


def test_2_半端なフレームは残す():
    F = load("h2frames")
    body = CURL[24:]
    frames, rest = F.read_frames(body[:-5])
    assert len(frames) == 2 and rest == body[27 + 13:-5], "そろっていない HEADERS は、残りとして返す"
    assert F.read_frames(b"") == ([], b"")


def test_3_フレームを作る():
    F = load("h2frames")
    assert F.frame(F.DATA, F.END_STREAM, 3, b"abc") == b"\x00\x00\x03\x00\x01\x00\x00\x00\x03abc"
    assert F.frame(F.HEADERS, 4, 0x80000005, b"") == b"\x00\x00\x00\x01\x04\x00\x00\x00\x05", "ストリーム番号は31ビット"
    assert F.settings(ack=True) == b"\x00\x00\x00\x04\x01\x00\x00\x00\x00"
    assert F.settings({4: 65535, 5: 16384}) == F.frame(4, 0, 0, struct.pack("!HIHI", 4, 65535, 5, 16384))
    assert F.window_update(0, 1048510465) == CURL[24 + 27:24 + 27 + 13]
    for bad in (0, 1 << 31):
        try:
            F.window_update(1, bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"増やす量 {bad} は ValueError")
    try:
        F.parse_settings(b"\x00" * 7)
    except ValueError:
        pass
    else:
        raise AssertionError("6の倍数でない SETTINGS は ValueError")


def test_4_HPACKの整数():
    F = load("h2frames")
    assert F.encode_int(10, 5) == b"\x0a"
    assert F.encode_int(1337, 5) == b"\x1f\x9a\x0a", "RFC 7541 の例：1337 を5ビットの前置きで"
    assert F.encode_int(42, 8) == b"\x2a"
    assert F.encode_int(31, 5) == b"\x1f\x00"
    assert F.encode_int(2, 7, 0x80) == b"\x82"
    for v, bits in ((10, 5), (1337, 5), (31, 5), (300, 7), (0, 4)):
        assert F.decode_int(F.encode_int(v, bits) + b"z", 0, bits) == (v, len(F.encode_int(v, bits)))


def test_5_返事のヘッダー():
    F = load("h2frames")
    assert F.response_headers(200) == b"\x88"
    assert F.response_headers(404) == b"\x8d"
    assert F.response_headers(201) == b"\x08\x03201", "静的表にない :status は、名前だけ索引（8）"
    hb = F.response_headers(200, {"Content-Type": "image/png"})
    assert hb == b"\x88\x00\x0ccontent-type\x09image/png", "名前は小文字・ハフマン符号は使わない"
    assert F.response_headers(200, {"content-length": 30000}) == b"\x88\x00\x0econtent-length\x0530000"
