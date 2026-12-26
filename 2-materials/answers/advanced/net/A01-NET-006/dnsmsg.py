"""DNS のメッセージを作る・読む（A01-NET-006-H1 の模範解答）。"""

import ipaddress
import struct

TYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28}
NAMES = {v: k for k, v in TYPES.items()}
RCODES = {0: "NOERROR", 1: "FORMERR", 2: "SERVFAIL", 3: "NXDOMAIN", 4: "NOTIMP", 5: "REFUSED"}


def encode_name(name):
    """"shop.test" → b"\\x04shop\\x04test\\x00"。ラベルは63バイトまで。"""
    out = b""
    for label in name.rstrip(".").split("."):
        if not label:
            continue
        b = label.encode()
        if len(b) > 63:
            raise ValueError(f"ラベルが長すぎる：{label}")
        out += bytes([len(b)]) + b
    return out + b"\x00"


def read_name(msg, pos):
    """pos から名前を読み、(名前, 次の位置) を返す。圧縮の指し先（上の2ビットが11）をたどる。"""
    labels, jumped, end, seen = [], False, pos, set()
    while True:
        if pos >= len(msg):
            raise ValueError("名前の途中で終わった")
        n = msg[pos]
        if n & 0xC0 == 0xC0:
            ptr = ((n & 0x3F) << 8) | msg[pos + 1]
            if ptr in seen:
                raise ValueError("圧縮の指し先がループしている")
            seen.add(ptr)
            if not jumped:
                end = pos + 2
            jumped = True
            pos = ptr
            continue
        if n == 0:
            if not jumped:
                end = pos + 1
            return ".".join(labels), end
        labels.append(msg[pos + 1:pos + 1 + n].decode())
        pos += 1 + n


def build_query(name, qtype="A", qid=0x1234, rd=True):
    flags = 0x0100 if rd else 0
    return struct.pack("!HHHHHH", qid, flags, 1, 0, 0, 0) + encode_name(name) + struct.pack("!HH", TYPES[qtype], 1)


def _rdata(msg, rtype, pos, length):
    data = msg[pos:pos + length]
    if rtype == 1:
        return str(ipaddress.IPv4Address(data))
    if rtype == 28:
        return str(ipaddress.IPv6Address(data))
    if rtype in (2, 5):
        return read_name(msg, pos)[0]
    if rtype == 15:
        return (struct.unpack("!H", data[:2])[0], read_name(msg, pos + 2)[0])
    if rtype == 16:
        out, p = [], 0
        while p < len(data):
            out.append(data[p + 1:p + 1 + data[p]].decode(errors="replace"))
            p += 1 + data[p]
        return out
    if rtype == 6:
        mname, p = read_name(msg, pos)
        rname, p = read_name(msg, p)
        serial, refresh, retry, expire, minimum = struct.unpack("!IIIII", msg[p:p + 20])
        return {"mname": mname, "rname": rname, "serial": serial, "refresh": refresh, "retry": retry,
                "expire": expire, "minimum": minimum}
    return data.hex()


def _rr(msg, pos):
    name, pos = read_name(msg, pos)
    rtype, rclass, ttl, length = struct.unpack("!HHIH", msg[pos:pos + 10])
    pos += 10
    rr = {"name": name, "type": NAMES.get(rtype, rtype), "ttl": ttl, "data": _rdata(msg, rtype, pos, length)}
    return rr, pos + length


def parse(msg):
    """メッセージ全体を辞書にする。"""
    if len(msg) < 12:
        raise ValueError("ヘッダーが12バイトない")
    qid, flags, qd, an, ns, ar = struct.unpack("!HHHHHH", msg[:12])
    out = {"id": qid, "qr": bool(flags & 0x8000), "aa": bool(flags & 0x0400), "tc": bool(flags & 0x0200),
           "rd": bool(flags & 0x0100), "ra": bool(flags & 0x0080), "ad": bool(flags & 0x0020),
           "rcode": RCODES.get(flags & 0xF, flags & 0xF), "questions": [], "answers": [], "authority": [],
           "additional": []}
    pos = 12
    for _ in range(qd):
        name, pos = read_name(msg, pos)
        qtype, qclass = struct.unpack("!HH", msg[pos:pos + 4])
        out["questions"].append((name, NAMES.get(qtype, qtype)))
        pos += 4
    for key, n in (("answers", an), ("authority", ns), ("additional", ar)):
        for _ in range(n):
            rr, pos = _rr(msg, pos)
            out[key].append(rr)
    return out


def _encode_rdata(rtype, data):
    if rtype == "A":
        return ipaddress.IPv4Address(data).packed
    if rtype == "AAAA":
        return ipaddress.IPv6Address(data).packed
    if rtype in ("CNAME", "NS"):
        return encode_name(data)
    if rtype == "MX":
        return struct.pack("!H", data[0]) + encode_name(data[1])
    if rtype == "TXT":
        parts = [data] if isinstance(data, str) else data
        out = b""
        for s in parts:
            b = s.encode()
            for i in range(0, max(len(b), 1), 255):        # 1つの文字列は255バイトまで
                out += bytes([len(b[i:i + 255])]) + b[i:i + 255]
        return out
    if rtype == "SOA":
        return (encode_name(data["mname"]) + encode_name(data["rname"]) +
                struct.pack("!IIIII", data["serial"], data["refresh"], data["retry"], data["expire"], data["minimum"]))
    raise ValueError(f"この種類は作れない：{rtype}")


def build_response(query, answers=(), rcode=0, authority=(), aa=True):
    """問い合わせに答える。answers・authority は (名前, 種類, TTL, データ) のリスト。圧縮はしない。"""
    qid, qflags = struct.unpack("!HH", query[:4])
    _name, end = read_name(query, 12)
    question = query[12:end + 4]
    flags = 0x8000 | (qflags & 0x0100) | (0x0400 if aa else 0) | (rcode & 0xF)
    out = struct.pack("!HHHHHH", qid, flags, 1, len(answers), len(authority), 0) + question
    for name, rtype, ttl, data in list(answers) + list(authority):
        rd = _encode_rdata(rtype, data)
        out += encode_name(name) + struct.pack("!HHIH", TYPES[rtype], 1, ttl, len(rd)) + rd
    return out
