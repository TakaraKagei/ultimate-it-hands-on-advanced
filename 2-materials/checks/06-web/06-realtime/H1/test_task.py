"""A01-WEB-006-H1 のチェック内容。値は RFC 6455 の 1.3 節と 5.7 節の例。"""

from helpers import load


def raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    return False


def test_1_握手():
    W = load("wsframe")
    assert W.accept_key("dGhlIHNhbXBsZSBub25jZQ==") == "s3pPLMBiTxaQ9kYGzzhZRbK+xOo="


def test_2_フレームを作る():
    W = load("wsframe")
    assert W.encode_frame(W.TEXT, "Hello") == bytes.fromhex("810548656c6c6f")
    assert W.encode_frame(W.TEXT, "Hello", bytes.fromhex("37fa213d")) == bytes.fromhex("818537fa213d7f9f4d5158")
    f = W.encode_frame(W.BINARY, b"a" * 256)
    assert f[:4] == bytes([0x82, 126, 1, 0]) and len(f) == 4 + 256
    f = W.encode_frame(W.BINARY, b"a" * 65536)
    assert f[:10] == bytes([0x82, 127, 0, 0, 0, 0, 0, 1, 0, 0]) and len(f) == 10 + 65536
    assert W.encode_frame(W.TEXT, "ab", fin=False)[0] == 0x01
    assert raises(lambda: W.encode_frame(W.PING, b"x" * 126), W.ProtocolError)
    assert raises(lambda: W.encode_frame(W.CLOSE, b"", fin=False), W.ProtocolError)
    c = W.client_frame(W.TEXT, "注文")
    assert c[1] & 0x80, "クライアントのフレームはマスクする"
    assert W.decode_frame(c)[0]["payload"] == "注文".encode()


def test_3_フレームを読む():
    W = load("wsframe")
    f, used = W.decode_frame(bytes.fromhex("818537fa213d7f9f4d5158") + b"rest")
    assert used == 11 and f == {"fin": True, "opcode": 1, "masked": True, "payload": b"Hello"}
    big = W.encode_frame(W.BINARY, b"z" * 70000, b"abcd")
    for cut in (1, 3, 9, 13, len(big) - 1):
        assert W.decode_frame(big[:cut]) is None, f"{cut}バイトでは足りない"
    assert W.decode_frame(big)[0]["payload"] == b"z" * 70000
    assert W.decode_frame(bytearray(bytes.fromhex("810548656c6c6f")))[0]["payload"] == b"Hello"


def test_4_はじく():
    W = load("wsframe")
    assert issubclass(W.ProtocolError, ValueError)
    assert raises(lambda: W.decode_frame(bytes.fromhex("810548656c6c6f"), require_mask=True), W.ProtocolError)
    assert raises(lambda: W.decode_frame(bytes([0xC1, 0x00])), W.ProtocolError), "RSV"
    assert raises(lambda: W.decode_frame(bytes([0x83, 0x00])), W.ProtocolError), "opcode 3"
    assert raises(lambda: W.decode_frame(bytes([0x89, 126, 0, 200]) + b"x" * 200), W.ProtocolError)
    assert raises(lambda: W.decode_frame(bytes([0x09, 0x00])), W.ProtocolError), "分けた ping"
    assert raises(lambda: W.decode_frame(bytes([0x82, 127, 0x80, 0, 0, 0, 0, 0, 0, 1])), W.ProtocolError)


def test_5_閉じる():
    W = load("wsframe")
    assert W.close_payload(1000) == b"\x03\xe8"
    assert W.close_payload(1001, "bye") == b"\x03\xe9bye"
    assert W.parse_close(b"\x03\xf1too big") == (1009, "too big")
    assert W.parse_close(b"") == (None, "")
    assert raises(lambda: W.parse_close(b"\x03"), W.ProtocolError)
