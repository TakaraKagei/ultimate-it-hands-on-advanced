"""A01-NET-008-H2 のチェック内容。pcap は、実験室で障害を再現したときの本物の記録。

hq-a0.pcap：本店で記録（r2a が ICMP を捨てていた）。hq-a0-icmp-on.pcap：ICMP を通したとき。
store007-e0.pcap：店（store007）で記録。
"""

import struct
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent


def packets(M, name):
    return [p for p in (M.parse(f) for _t, f, _o in M.read_frames(str(HERE.parent / name))) if p]


def test_1_記録を読む():
    M = load("mtudiag")
    fr = M.read_frames(str(HERE.parent / "hq-a0.pcap"))
    assert len(fr) == 284
    t, data, orig = fr[0]
    assert isinstance(t, float) and len(data) <= 200 and orig >= len(data), "記録は先頭200バイトまで（-s 200）"
    bad = HERE.parent / "server.log"
    try:
        M.read_frames(str(bad))
    except ValueError:
        pass
    else:
        raise AssertionError("pcap でなければ ValueError")


def test_2_MSSを読む():
    M = load("mtudiag")
    assert M.tcp_mss(bytes([2, 4, 0x05, 0xB4, 4, 2, 8, 10]) + bytes(8)) == 1460
    assert M.tcp_mss(bytes([1, 1, 2, 4, 0x05, 0x3C])) == 1340
    assert M.tcp_mss(bytes([1, 1, 0, 0])) is None
    syn = [p for p in packets(M, "store007-e0.pcap") if p["proto"] == "tcp" and p["flags"] == "S"][0]
    assert syn["src"] == "10.7.0.2" and syn["dst"] == "10.0.1.10" and syn["dport"] == 8080
    assert syn["mss"] == 1460 and syn["df"] and syn["payload"] == 0


def test_3_ICMPを読む():
    M = load("mtudiag")
    icmp = [p for p in packets(M, "hq-a0-icmp-on.pcap") if p["proto"] == "icmp"]
    assert icmp, "ICMP を通したときの記録には、ICMP がある"
    p = icmp[0]
    assert (p["type"], p["code"], p["mtu"]) == (3, 4, 1380)
    assert p["src"] == "10.0.1.1" and p["dst"] == "10.0.1.10" and p["orig_dst"] == "10.7.0.2"
    assert not [p for p in packets(M, "hq-a0.pcap") if p["proto"] == "icmp"]


def test_4_診断():
    M = load("mtudiag")
    d = M.diagnose(packets(M, "hq-a0.pcap"))
    assert d["verdict"] == "blackhole" and d["ptb"] == [] and d["retrans_max_total"] == 1500
    assert d["client_mss"] == 1460 and d["server_mss"] == 1460 and d["retrans"] == 68
    d = M.diagnose(packets(M, "hq-a0-icmp-on.pcap"))
    assert d["verdict"] == "pmtu" and d["ptb"] == [1380] and d["server_mss"] == 1340
    d = M.diagnose(packets(M, "store007-e0.pcap"))
    assert d["verdict"] == "ok" and d["max_server_total"] <= 1380, "店の側では、大きいパケットは1つも届いていない"
    assert struct.calcsize("!H") == 2
