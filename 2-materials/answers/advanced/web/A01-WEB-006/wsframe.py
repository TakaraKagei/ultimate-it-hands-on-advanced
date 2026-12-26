"""WebSocket（RFC 6455）の握手とフレーム（A01-WEB-006-H1 の模範解答）。"""

import base64
import hashlib
import os
import struct

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
CONT, TEXT, BINARY, CLOSE, PING, PONG = 0x0, 0x1, 0x2, 0x8, 0x9, 0xA


class ProtocolError(ValueError):
    pass


def accept_key(key):
    return base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()


def mask(data, key):
    return bytes(b ^ key[i % 4] for i, b in enumerate(data))


def encode_frame(opcode, payload, mask_key=None, fin=True):
    """フレームのバイト列。mask_key（4バイト）を渡すとマスクする（クライアントが送るとき）。"""
    if isinstance(payload, str):
        payload = payload.encode()
    if opcode >= 0x8 and (len(payload) > 125 or not fin):
        raise ProtocolError("制御フレームは125バイトまで、分けてはいけない")
    head = bytes([(0x80 if fin else 0) | opcode])
    m = 0x80 if mask_key is not None else 0
    n = len(payload)
    if n <= 125:
        head += bytes([m | n])
    elif n < 1 << 16:
        head += bytes([m | 126]) + struct.pack(">H", n)
    else:
        head += bytes([m | 127]) + struct.pack(">Q", n)
    if mask_key is not None:
        return head + mask_key + mask(payload, mask_key)
    return head + payload


def client_frame(opcode, payload):
    return encode_frame(opcode, payload, os.urandom(4))


def decode_frame(buf, require_mask=False):
    """buf の先頭のフレームを読む。足りなければ None。読めたら (フレームの辞書, 使ったバイト数)。"""
    if len(buf) < 2:
        return None
    b0, b1 = buf[0], buf[1]
    if b0 & 0x70:
        raise ProtocolError("RSV ビットが立っている")
    fin, opcode, masked, n = bool(b0 & 0x80), b0 & 0x0F, bool(b1 & 0x80), b1 & 0x7F
    if opcode not in (CONT, TEXT, BINARY, CLOSE, PING, PONG):
        raise ProtocolError(f"知らない opcode {opcode:#x}")
    pos = 2
    if n == 126:
        if len(buf) < 4:
            return None
        n = struct.unpack(">H", buf[2:4])[0]
        pos = 4
    elif n == 127:
        if len(buf) < 10:
            return None
        n = struct.unpack(">Q", buf[2:10])[0]
        if n >> 63:
            raise ProtocolError("64ビットの長さの最上位ビットは0")
        pos = 10
    if opcode >= 0x8 and (n > 125 or not fin):
        raise ProtocolError("制御フレームは125バイトまで、分けてはいけない")
    if require_mask and not masked:
        raise ProtocolError("クライアントからのフレームはマスクする")
    key = b""
    if masked:
        if len(buf) < pos + 4:
            return None
        key = bytes(buf[pos:pos + 4])
        pos += 4
    if len(buf) < pos + n:
        return None
    payload = bytes(buf[pos:pos + n])
    if masked:
        payload = mask(payload, key)
    return {"fin": fin, "opcode": opcode, "masked": masked, "payload": payload}, pos + n


def close_payload(code, reason=""):
    return struct.pack(">H", code) + reason.encode()


def parse_close(payload):
    if not payload:
        return None, ""
    if len(payload) == 1:
        raise ProtocolError("close の中身は0バイトか2バイト以上")
    return struct.unpack(">H", payload[:2])[0], payload[2:].decode()
