"""A01-NET-006-H1 のチェック内容。*-response.bin は、インターネットの DNS（1.1.1.1）から受け取った本物の答え。"""

import struct
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent


def read(name):
    return (HERE.parent / name).read_bytes()


def test_1_名前():
    D = load("dnsmsg")
    assert D.encode_name("shop.test") == b"\x04shop\x04test\x00"
    assert D.encode_name("shop.test.") == b"\x04shop\x04test\x00"
    try:
        D.encode_name("a" * 64 + ".test")
    except ValueError:
        pass
    else:
        raise AssertionError("64バイトのラベルは ValueError")
    msg = b"\x00" * 12 + b"\x04shop\x04test\x00" + b"\x04menu\xc0\x0c"
    assert D.read_name(msg, 12) == ("shop.test", 23)
    assert D.read_name(msg, 23) == ("menu.shop.test", 30), "圧縮の指し先（0xC0 0x0C）をたどり、次の位置は指し先の直後"
    loop = b"\x00" * 12 + b"\xc0\x0c"
    try:
        D.read_name(loop, 12)
    except ValueError:
        pass
    else:
        raise AssertionError("自分を指す圧縮は ValueError")


def test_2_問い合わせを作る():
    D = load("dnsmsg")
    q = D.build_query("menu.shop.test", "A", qid=0xBEEF)
    assert q[:12] == struct.pack("!HHHHHH", 0xBEEF, 0x0100, 1, 0, 0, 0)
    assert q[12:] == b"\x04menu\x04shop\x04test\x00\x00\x01\x00\x01"
    assert D.build_query("shop.test", "MX", rd=False)[2:4] == b"\x00\x00"


def test_3_本物のMXの答え():
    D = load("dnsmsg")
    r = D.parse(read("mx-response.bin"))
    assert r["id"] == 0x5A5A and r["qr"] and r["rd"] and r["ra"] and not r["aa"]
    assert r["rcode"] == "NOERROR" and r["questions"] == [("gmail.com", "MX")]
    assert len(r["answers"]) == 5
    assert r["answers"][0] == {"name": "gmail.com", "type": "MX", "ttl": 3122, "data": (5, "gmail-smtp-in.l.google.com")}
    assert sorted(a["data"][0] for a in r["answers"]) == [5, 10, 20, 30, 40]


def test_4_本物のTXTの答え():
    D = load("dnsmsg")
    r = D.parse(read("txt-response.bin"))
    assert r["answers"][0]["type"] == "TXT" and r["answers"][0]["ttl"] == 300
    assert r["answers"][0]["data"] == ["v=DMARC1; p=reject; rua=mailto:mailauth-reports@google.com"]


def test_5_答えを作って読む():
    D = load("dnsmsg")
    q = D.build_query("menu.shop.test", "A", qid=7)
    r = D.parse(D.build_response(q, [("menu.shop.test", "A", 30, "10.0.0.5")]))
    assert r["id"] == 7 and r["qr"] and r["aa"] and r["rd"] and r["rcode"] == "NOERROR"
    assert r["answers"] == [{"name": "menu.shop.test", "type": "A", "ttl": 30, "data": "10.0.0.5"}]
    soa = {"mname": "ns.shop.test", "rname": "admin.shop.test", "serial": 1, "refresh": 3600, "retry": 600,
           "expire": 86400, "minimum": 30}
    r = D.parse(D.build_response(q, [], 3, [("shop.test", "SOA", 300, soa)]))
    assert r["rcode"] == "NXDOMAIN" and r["answers"] == [] and r["authority"][0]["data"] == soa
    many = [("shop.test", "AAAA", 60, "2001:db8::1"), ("www.shop.test", "CNAME", 300, "menu.shop.test"),
            ("shop.test", "MX", 3600, [10, "mail.shop.test"]), ("shop.test", "TXT", 60, "v=spf1 -all")]
    got = D.parse(D.build_response(q, many))["answers"]
    assert [g["data"] for g in got] == ["2001:db8::1", "menu.shop.test", (10, "mail.shop.test"), ["v=spf1 -all"]]
    long_txt = "x" * 300
    assert D.parse(D.build_response(q, [("shop.test", "TXT", 60, long_txt)]))["answers"][0]["data"] == ["x" * 255, "x" * 45], \
        "TXT の1つの文字列は255バイトまで。長いものは分ける"
