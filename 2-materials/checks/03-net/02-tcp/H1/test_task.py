"""A01-NET-002-H1 のチェック内容。RAW は、Linux の実験室で、送っている途中のソケットから読んだ本物の TCP_INFO。"""

import socket
import struct
import sys

from helpers import load

RAW = bytes.fromhex(
    "0100000000077700b09b040000000000a8050000180200008f000000000000000000000000000000000000000400000000000000d00a000004000000dc05000058fa0000c58d01009e0300008e00000090000000a805000003000000000000009038000018000000687e250000000000ffffffffffffffffd8078d0000000000000000000000000098190000f3060000a0cd29007988010000000000981900002dbf1e000000000098382a0000000000c03f0500000000000000000000000000f21800000000000070b8900000000000c0870000000000000000000000000000000000000000480000ff0000000000000000000000000000"
)


def test_1_本物のTCP_INFOを読む():
    T = load("tcpinfo")
    d = T.parse(RAW)
    assert d["state"] == "ESTABLISHED" and d["ca_state"] == "Open"
    assert d["snd_mss"] == 1448 and d["snd_cwnd"] == 144 and d["snd_ssthresh"] == 142
    assert d["rtt_us"] == 101829 and d["min_rtt_us"] == 100473 and d["rto_us"] == 302000
    assert d["total_retrans"] == 24 and d["bytes_acked"] == 9242584, "u64 の位置（120）に注意"
    assert d["busy_us"] == 2767000 and d["rwnd_limited_us"] == 344000 and d["sndbuf_limited_us"] == 0
    assert d["snd_wnd"] == 4718592
    assert d["cwnd_bytes"] == 144 * 1448 and d["ssthresh_infinite"] is False


def test_2_作ったバイト列と割合():
    T = load("tcpinfo")
    raw = bytearray(232)
    raw[0], raw[1] = 2, 4
    struct.pack_into("<I", raw, 76, 0x7FFFFFFF)
    struct.pack_into("<I", raw, 80, 10)
    struct.pack_into("<I", raw, 16, 1000)
    struct.pack_into("<QQQ", raw, 168, 1000, 250, 500)
    d = T.parse(bytes(raw))
    assert d["state"] == "SYN_SENT" and d["ca_state"] == "Loss"
    assert d["ssthresh_infinite"] is True and d["cwnd_bytes"] == 10000
    assert T.limited_by(d) == {"rwnd": 0.25, "sndbuf": 0.5}
    raw[168:176] = bytes(8)
    assert T.limited_by(T.parse(bytes(raw))) == {"rwnd": 0.0, "sndbuf": 0.0}, "busy が0なら両方0"
    try:
        T.parse(RAW[:100])
    except ValueError:
        pass
    else:
        raise AssertionError("短すぎるバイト列は ValueError")


def test_3_Linuxなら本物のソケット():
    T = load("tcpinfo")
    if not sys.platform.startswith("linux"):
        return                                   # macOS などでは、TCP_INFO の形が違うので飛ばす
    srv = socket.create_server(("127.0.0.1", 0))
    c = socket.create_connection(srv.getsockname())
    s, _ = srv.accept()
    d = T.get(c)
    assert d["state"] == "ESTABLISHED" and d["snd_mss"] > 0 and d["snd_cwnd"] >= 1
    for x in (c, s, srv):
        x.close()
