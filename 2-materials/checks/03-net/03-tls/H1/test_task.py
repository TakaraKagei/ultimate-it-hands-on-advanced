"""A01-NET-003-H1 のチェック内容。tls13-*.bin・tls12-*.bin は、Linux の実験室で、中継（tools/tap.py）が記録した本物の握手。"""

import struct
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent


def read(name):
    return (HERE.parent / name).read_bytes()


def test_1_レコードに分ける():
    P = load("tlsparse")
    recs = P.records(read("tls13-c2s.bin"))
    assert [r[0] for r in recs] == [22, 20, 23, 23], "種類の番号（22 handshake・20・23 application_data）"
    assert recs[0][1] == 0x0301 and len(recs[0][2]) == 1542, "最初のレコードの版と長さ"
    half = struct.pack("!BHH", 23, 0x0303, 100) + b"x" * 40
    assert P.records(read("tls13-c2s.bin")[:5 + 1542] + half) == recs[:1], "最後の半端なレコードは捨てる"
    assert P.records(b"") == []


def test_2_握手のメッセージに分ける():
    P = load("tlsparse")
    body = bytes([14, 0, 0, 0]) + bytes([2, 0, 0, 3]) + b"abc"
    assert P.handshakes(body) == [(14, b""), (2, b"abc")]
    recs = P.records(read("tls12-s2c.bin"))
    names = [m for _t, _v, b in recs if _t == 22 for m, _ in P.handshakes(b)]
    assert names[:4] == [2, 11, 12, 14], "TLS 1.2 では、証明書（11）が暗号にされずに見える"


def test_3_ClientHelloを読む():
    P = load("tlsparse")
    rec = P.records(read("tls13-c2s.bin"))[0]
    (mtype, msg), = P.handshakes(rec[2])
    assert mtype == 1
    ch = P.parse_client_hello(msg)
    assert ch["legacy_version"] == 0x0303
    assert ch["versions"] == [0x0304, 0x0303], "supported_versions（43）"
    assert ch["sni"] == "orders.shop.test"
    assert ch["alpn"] == ["http/1.1"]
    assert ch["ciphers"][:3] == [0x1302, 0x1303, 0x1301] and len(ch["ciphers"]) == 17
    assert ch["groups"][:3] == [0x11EC, 0x001D, 0x0017], "supported_groups（10）"
    assert ch["key_shares"] == [0x11EC, 0x001D], "key_share（51）のグループの番号"


def test_4_ServerHelloを読む():
    P = load("tlsparse")
    for name, ver, cipher, group in (("tls13", 0x0304, 0x1302, 0x11EC), ("tls12", 0x0303, 0xC02C, None)):
        rec = P.records(read(f"{name}-s2c.bin"))[0]
        mtype, msg = P.handshakes(rec[2])[0]
        sh = P.parse_server_hello(msg)
        assert (sh["version"], sh["cipher"], sh["group"]) == (ver, cipher, group), f"{name}：{sh}"


def test_5_まとめ():
    P = load("tlsparse")
    s = P.summary(read("tls13-c2s.bin"), read("tls13-s2c.bin"))
    assert s["client_hello"]["sni"] == "orders.shop.test"
    assert s["server_hello"]["version"] == 0x0304
    assert s["c2s"][0] == ("handshake", 1542, ["client_hello"])
    assert [k for k, _n, _m in s["s2c"]].count("handshake") == 1, "TLS 1.3 では、ServerHello のあとは暗号にされる"
    assert s["s2c"][2][0] == "application_data"
    s12 = P.summary(read("tls12-c2s.bin"), read("tls12-s2c.bin"))
    assert "certificate" in [m for _k, _n, ms in s12["s2c"] for m in ms]
