"""A01-COMP-004-H1 のチェック内容。フレームは、学習者のコードを使わずに、ここで組み立てる。"""

import struct
import zlib

from helpers import load


def make(kind, flags, body):
    head = bytes([0x20 | flags, kind]) + struct.pack(">H", len(body)) + body
    return b"KM" + head + struct.pack("<I", zlib.crc32(head))


SALE = make(1, 0b0011, struct.pack(">IHBB", 1782864000, 102, 2, 2)
            + struct.pack(">Hb", 1002, 2) + (520).to_bytes(3, "big")
            + struct.pack(">Hb", 9001, -1) + (89800).to_bytes(3, "big"))
CHECK = make(2, 0, struct.pack(">IHBB", 1782864100, 103, 1, 0b1011_0001))


def test_1_売上を読む():
    P = load("pos_frame")
    f, nxt = P.parse_frame(SALE)
    assert nxt == len(SALE), "次の位置は、CRCの4バイトの後"
    assert f["version"] == 2 and f["kind"] == 1
    assert f["flags"] == {"refund": True, "member": True, "test": False, "resent": False}, f"印の読み方を確かめよう：{f['flags']}"
    assert (f["time"], f["store"], f["register"]) == (1782864000, 102, 2), "数はビッグエンディアン"
    assert f["items"] == [(1002, 2, 520), (9001, -1, 89800)], f"数量は符号つき、単価は3バイト：{f['items']}"
    assert f["amount"] == 2 * 520 - 89800


def test_2_点検と2つ続いたフレーム():
    P = load("pos_frame")
    data = CHECK + SALE
    f, nxt = P.parse_frame(data, 0)
    assert f["kind"] == 2 and f["low_paper"] is True and f["drawer_open"] is False and f["battery"] == 11, f"状態のビットを確かめよう：{f}"
    g, _ = P.parse_frame(data, nxt)
    assert g["store"] == 102, "pos から読み始めよう"


def test_3_壊れたフレーム():
    P = load("pos_frame")
    bad = bytearray(SALE); bad[12] ^= 0x10
    for d, reason in ((b"XX" + SALE[2:], "magic"), (bytes(bad), "crc"), (SALE[:-1], "short")):
        try:
            P.parse_frame(d)
        except P.FrameError as e:
            assert e.reason == reason, f"理由は {reason}：{e.reason}"
            assert isinstance(e, ValueError), "FrameError は ValueError の仲間にしよう"
        else:
            raise AssertionError(f"{reason} のとき FrameError にしよう")
    be = bytearray(SALE); be[-4:] = SALE[-4:][::-1]
    try:
        P.parse_frame(bytes(be))
    except P.FrameError:
        pass
    else:
        raise AssertionError("CRC はリトルエンディアンで読もう（ビッグエンディアンの CRC は誤り）")


def test_4_ログ全体と集計():
    P = load("pos_frame")
    test_sale = make(1, 0b0100, struct.pack(">IHBB", 1782864200, 101, 1, 1) + struct.pack(">Hb", 1001, 3) + (450).to_bytes(3, "big"))
    bad = bytearray(SALE); bad[20] ^= 1
    log = CHECK + bytes(bad) + SALE + test_sale + SALE
    frames, errors = P.read_log(log)
    assert len(frames) == 4 and errors >= 1, f"壊れたフレームを飛ばして、次の目印から読み直そう：{len(frames)}件・{errors}回"
    s = P.summarize(frames)
    assert s["sales"] == 2 * (2 * 520 - 89800), "テスト送信は集計に入れない"
    assert s["by_store"] == {102: 2 * (2 * 520 - 89800)}
    assert s["items"] == {1002: 4, 9001: -2}
    built = P.build_sale(1782864000, 102, 2, [(1002, 2, 520), (9001, -1, 89800)], flags=0b0011)
    assert built == SALE, "build_sale のバイト列が、形式どおりになっていない"
