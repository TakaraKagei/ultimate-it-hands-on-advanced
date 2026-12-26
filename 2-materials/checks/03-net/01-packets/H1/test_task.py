"""A01-NET-001-H1 のチェック内容。"""

import sys
import tempfile
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pcapgen as G  # noqa: E402


def write(data):
    p = Path(tempfile.mkdtemp()) / "t.pcap"
    p.write_bytes(data)
    return p


def test_1_小さなpcapを読む():
    R = load("pcapread")
    frames = [(100.25, G.frame(40000, 8080, 1000, 0, "S", opts=b"\x02\x04\x05\xb4")),
              (100.5, G.frame(8080, 40000, 5000, 1001, "SA")),
              (100.75, G.frame(40000, 8080, 1001, 5001, "PA", b"GET / HTTP/1.1\r\n\r\n")),
              (101.0, G.frame(8080, 40000, 5001, 1019, "FA")),
              (101.5, G.frame(8080, 40000, 5002, 1019, "R"))]
    ps = R.read_pcap(write(G.pcap(frames)))
    assert len(ps) == 5
    a = ps[0]
    assert (a["src"], a["dst"], a["sport"], a["dport"], a["seq"], a["ack"]) == ("127.0.0.1", "127.0.0.1", 40000, 8080, 1000, 0)
    assert a["flags"] == "S" and a["length"] == 0, "TCP のオプションは、中身の長さに入れない"
    assert [p["flags"] for p in ps] == ["S", "SA", "PA", "FA", "R"], "フラグは S, F, R, P, A の順の文字列（SA・PA・FA）"
    assert ps[2]["length"] == 18
    assert abs(ps[0]["ts"] - 100.25) < 1e-6 and abs(ps[4]["ts"] - 101.5) < 1e-6


def test_2_いろいろな形():
    R = load("pcapread")
    f = [(5.000000123, G.frame(1, 2, 3, 4, "PA", b"x" * 1000))]
    for kw in ({"big_endian": True}, {"nano": True}, {"snap": 60}):
        ps = R.read_pcap(write(G.pcap(f, **kw)))
        assert len(ps) == 1 and ps[0]["length"] == 1000, f"{kw}：記録を切っていても、長さは IP のヘッダーから求める"
    assert abs(R.read_pcap(write(G.pcap(f, nano=True)))[0]["ts"] - 5.000000123) < 1e-9, "ナノ秒の pcap"
    other = b"\x00" * 12 + b"\x86\xdd" + b"\x00" * 40      # IPv6 は読まずに飛ばす
    assert len(R.read_pcap(write(G.pcap([(1.0, other)] + f)))) == 1
    for bad in (b"\x0a\x0d\x0d\x0a" + b"\x00" * 40, G.pcap(f, linktype=113)):
        try:
            R.read_pcap(write(bad))
        except ValueError:
            pass
        else:
            raise AssertionError("pcap でない・Ethernet でないときは ValueError")


def test_3_本物の記録():
    R = load("pcapread")
    ps = R.read_pcap(HERE.parent / "sample.pcap")
    assert len(ps) == 845, "tcpdump で記録した本物（損失8%で40回）"
    assert ps[0]["flags"] == "S" and ps[1]["flags"] == "SA" and ps[2]["flags"] == "A"
    assert sum(p["length"] for p in ps if p["dport"] == 8080) == 1630
