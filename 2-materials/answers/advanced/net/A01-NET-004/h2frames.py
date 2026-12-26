"""HTTP/2 のフレームと、HPACK の一部を扱う（A01-NET-004-H1 の模範解答）。"""

import struct

PREFACE = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"
DATA, HEADERS, PRIORITY, RST_STREAM, SETTINGS, PUSH_PROMISE, PING, GOAWAY, WINDOW_UPDATE, CONTINUATION = range(10)
NAMES = ["DATA", "HEADERS", "PRIORITY", "RST_STREAM", "SETTINGS", "PUSH_PROMISE", "PING", "GOAWAY",
         "WINDOW_UPDATE", "CONTINUATION"]
END_STREAM, ACK, END_HEADERS, PADDED, PRIORITY_FLAG = 0x1, 0x1, 0x4, 0x8, 0x20
INITIAL_WINDOW_SIZE, MAX_FRAME_SIZE = 0x4, 0x5
STATIC_STATUS = {200: 8, 204: 9, 206: 10, 304: 11, 400: 12, 404: 13, 500: 14}


def frame(ftype, flags, stream, payload=b""):
    """9バイトの頭（長さ24ビット・種類・フラグ・ストリーム31ビット）＋中身。"""
    if len(payload) >= 1 << 24:
        raise ValueError("中身が長すぎる")
    return struct.pack("!I", len(payload))[1:] + bytes([ftype, flags]) + struct.pack("!I", stream & 0x7FFFFFFF) + payload


def read_frames(buf):
    """バイト列から、そろっているフレームを [(種類, フラグ, ストリーム, 中身), ...] で返す。残りも返す。"""
    out, pos = [], 0
    while pos + 9 <= len(buf):
        length = int.from_bytes(buf[pos:pos + 3], "big")
        if pos + 9 + length > len(buf):
            break
        ftype, flags = buf[pos + 3], buf[pos + 4]
        stream = struct.unpack("!I", buf[pos + 5:pos + 9])[0] & 0x7FFFFFFF
        out.append((ftype, flags, stream, bytes(buf[pos + 9:pos + 9 + length])))
        pos += 9 + length
    return out, bytes(buf[pos:])


def parse_settings(payload):
    """SETTINGS の中身（6バイトずつ：番号2・値4）を辞書にする。"""
    if len(payload) % 6:
        raise ValueError("SETTINGS の長さが6の倍数でない")
    return {k: v for k, v in (struct.unpack("!HI", payload[i:i + 6]) for i in range(0, len(payload), 6))}


def settings(params=None, ack=False):
    if ack:
        return frame(SETTINGS, ACK, 0)
    body = b"".join(struct.pack("!HI", k, v) for k, v in (params or {}).items())
    return frame(SETTINGS, 0, 0, body)


def window_update(stream, increment):
    if not 1 <= increment < 1 << 31:
        raise ValueError("増やす量は1以上2^31未満")
    return frame(WINDOW_UPDATE, 0, stream, struct.pack("!I", increment))


def parse_window_update(payload):
    return struct.unpack("!I", payload)[0] & 0x7FFFFFFF


def encode_int(value, prefix_bits, first=0):
    """HPACK の整数（RFC 7541 5.1）。first は最初のバイトの上の桁（フラグ）。"""
    limit = (1 << prefix_bits) - 1
    if value < limit:
        return bytes([first | value])
    out = [first | limit]
    value -= limit
    while value >= 128:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def decode_int(data, pos, prefix_bits):
    """(値, 次の位置) を返す。"""
    limit = (1 << prefix_bits) - 1
    value = data[pos] & limit
    pos += 1
    if value < limit:
        return value, pos
    shift = 0
    while True:
        b = data[pos]
        pos += 1
        value += (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return value, pos


def _literal(s):
    b = s.encode()
    return encode_int(len(b), 7) + b                     # ハフマン符号は使わない（H=0）


def response_headers(status, headers=None):
    """返事のヘッダーの塊。:status は静的表にあれば1バイト、ほかは「索引に入れない・新しい名前」の形。"""
    if status in STATIC_STATUS:
        out = encode_int(STATIC_STATUS[status], 7, 0x80)
    else:
        out = encode_int(8, 4) + _literal(str(status))   # 名前は静的表の8（:status）
    for name, value in (headers or {}).items():
        out += b"\x00" + _literal(name.lower()) + _literal(str(value))
    return out


def describe(f):
    """(種類, フラグ, ストリーム, 中身) を、人が読める1行にする。"""
    ftype, flags, stream, payload = f
    name = NAMES[ftype] if ftype < len(NAMES) else str(ftype)
    extra = ""
    if ftype == SETTINGS and not flags & ACK:
        extra = str(parse_settings(payload))
    elif ftype == WINDOW_UPDATE:
        extra = f"+{parse_window_update(payload)}"
    return f"{name} stream={stream} flags=0x{flags:02x} len={len(payload)} {extra}".rstrip()
