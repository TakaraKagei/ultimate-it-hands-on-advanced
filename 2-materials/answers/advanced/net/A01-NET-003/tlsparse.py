"""TLS のレコードと、ClientHello・ServerHello を読む（A01-NET-003-H1 の模範解答）。"""

import struct

CONTENT = {20: "change_cipher_spec", 21: "alert", 22: "handshake", 23: "application_data"}
HANDSHAKE = {1: "client_hello", 2: "server_hello", 4: "new_session_ticket", 8: "encrypted_extensions",
             11: "certificate", 12: "server_key_exchange", 13: "certificate_request", 14: "server_hello_done",
             15: "certificate_verify", 16: "client_key_exchange", 20: "finished"}
VERSIONS = {0x0301: "TLS 1.0", 0x0302: "TLS 1.1", 0x0303: "TLS 1.2", 0x0304: "TLS 1.3"}
CIPHERS = {0x1301: "TLS_AES_128_GCM_SHA256", 0x1302: "TLS_AES_256_GCM_SHA384", 0x1303: "TLS_CHACHA20_POLY1305_SHA256",
           0xC02B: "ECDHE-ECDSA-AES128-GCM-SHA256", 0xC02C: "ECDHE-ECDSA-AES256-GCM-SHA384",
           0xC02F: "ECDHE-RSA-AES128-GCM-SHA256", 0xC030: "ECDHE-RSA-AES256-GCM-SHA384",
           0xCCA9: "ECDHE-ECDSA-CHACHA20-POLY1305"}
GROUPS = {0x0017: "secp256r1", 0x0018: "secp384r1", 0x001D: "x25519", 0x001E: "x448", 0x11EC: "X25519MLKEM768"}


def records(data):
    """TCP のバイト列を、TLS のレコード [(種類の番号, 版, 中身), ...] に分ける。最後の半端な分は捨てる。"""
    out, pos = [], 0
    while pos + 5 <= len(data):
        ctype, ver, length = struct.unpack("!BHH", data[pos:pos + 5])
        if pos + 5 + length > len(data):
            break
        out.append((ctype, ver, data[pos + 5:pos + 5 + length]))
        pos += 5 + length
    return out


def handshakes(body):
    """handshake のレコードの中身を、[(メッセージの番号, 中身), ...] に分ける。"""
    out, pos = [], 0
    while pos + 4 <= len(body):
        mtype = body[pos]
        length = int.from_bytes(body[pos + 1:pos + 4], "big")
        out.append((mtype, body[pos + 4:pos + 4 + length]))
        pos += 4 + length
    return out


def _u16_list(b):
    return [struct.unpack("!H", b[i:i + 2])[0] for i in range(0, len(b) - 1, 2)]


def _extensions(b):
    out, pos = {}, 0
    while pos + 4 <= len(b):
        etype, length = struct.unpack("!HH", b[pos:pos + 4])
        out[etype] = b[pos + 4:pos + 4 + length]
        pos += 4 + length
    return out


def parse_client_hello(msg):
    """ClientHello の中身から、ciphers・versions・groups・key_shares・sni・alpn を取り出す。"""
    pos = 2 + 32                                   # legacy_version と random
    sid = msg[pos]
    pos += 1 + sid
    clen = struct.unpack("!H", msg[pos:pos + 2])[0]
    ciphers = _u16_list(msg[pos + 2:pos + 2 + clen])
    pos += 2 + clen
    pos += 1 + msg[pos]                            # compression
    elen = struct.unpack("!H", msg[pos:pos + 2])[0]
    ext = _extensions(msg[pos + 2:pos + 2 + elen])
    out = {"legacy_version": struct.unpack("!H", msg[:2])[0], "ciphers": ciphers,
           "versions": [], "groups": [], "key_shares": [], "sni": None, "alpn": []}
    if 0 in ext:                                   # server_name
        e = ext[0]
        n = struct.unpack("!H", e[3:5])[0]
        out["sni"] = e[5:5 + n].decode()
    if 43 in ext:                                  # supported_versions
        out["versions"] = _u16_list(ext[43][1:1 + ext[43][0]])
    if 10 in ext:                                  # supported_groups
        out["groups"] = _u16_list(ext[10][2:])
    if 51 in ext:                                  # key_share
        e, p = ext[51][2:], 0
        while p + 4 <= len(e):
            g, n = struct.unpack("!HH", e[p:p + 4])
            out["key_shares"].append(g)
            p += 4 + n
    if 16 in ext:                                  # ALPN
        e, p = ext[16][2:], 0
        while p < len(e):
            n = e[p]
            out["alpn"].append(e[p + 1:p + 1 + n].decode())
            p += 1 + n
    return out


def parse_server_hello(msg):
    """ServerHello の中身から、version（supported_versions があればそれ）・cipher・group を取り出す。"""
    pos = 2 + 32
    sid = msg[pos]
    pos += 1 + sid
    cipher = struct.unpack("!H", msg[pos:pos + 2])[0]
    pos += 3                                       # cipher と compression
    ext = {}
    if pos + 2 <= len(msg):
        elen = struct.unpack("!H", msg[pos:pos + 2])[0]
        ext = _extensions(msg[pos + 2:pos + 2 + elen])
    version = struct.unpack("!H", ext[43][:2])[0] if 43 in ext else struct.unpack("!H", msg[:2])[0]
    group = struct.unpack("!H", ext[51][:2])[0] if 51 in ext else None
    return {"version": version, "cipher": cipher, "group": group}


def summary(c2s, s2c):
    """行き・帰りのバイト列から、見えるもの（平文の握手）と見えないものをまとめる。"""
    out = {"client_hello": None, "server_hello": None, "c2s": [], "s2c": []}
    for side, data in (("c2s", c2s), ("s2c", s2c)):
        for ctype, _ver, body in records(data):
            names = []
            if ctype == 22:
                for mtype, m in handshakes(body):
                    names.append(HANDSHAKE.get(mtype, str(mtype)))
                    if mtype == 1 and out["client_hello"] is None:
                        out["client_hello"] = parse_client_hello(m)
                    if mtype == 2 and out["server_hello"] is None:
                        out["server_hello"] = parse_server_hello(m)
            out[side].append((CONTENT.get(ctype, str(ctype)), len(body), names))
    return out
