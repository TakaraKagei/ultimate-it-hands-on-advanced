"""A01-NET-007-H1 のチェック内容。ll-linux.json は、実験室の Linux が実際に作ったリンクローカルアドレス。"""

import json
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent
SITE = "2001:db8:4b00::/48"


def test_1_省略のない形():
    V = load("v6plan")
    assert V.expand("2001:db8::1") == "2001:0db8:0000:0000:0000:0000:0000:0001"
    assert V.expand("::") == "0000:0000:0000:0000:0000:0000:0000:0000"
    assert V.expand("FE80::5054:FF:FE12:3456") == "fe80:0000:0000:0000:5054:00ff:fe12:3456"
    for bad in ("2001:db8::1::2", "2001:db8:1:2:3:4:5:6:7", "2001:db8::12345", "2001:db8::xyz"):
        try:
            V.expand(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} は ValueError")


def test_2_RFC5952の形():
    V = load("v6plan")
    cases = {
        "2001:0db8:0000:0000:0000:0000:0000:0001": "2001:db8::1",
        "2001:db8:0:0:1:0:0:1": "2001:db8::1:0:0:1",      # 同じ長さなら前を省く
        "2001:db8:0:1:0:0:0:1": "2001:db8:0:1::1",        # 長いほうを省く
        "2001:db8:0:1:1:1:1:1": "2001:db8:0:1:1:1:1:1",   # 0が1つだけなら省かない
        "2001:DB8:4B00:0:0:0:0:80": "2001:db8:4b00::80",  # 小文字
        "0:0:0:0:0:0:0:0": "::",
        "2001:db8:1:0:0:0:0:0": "2001:db8:1::",
    }
    for a, want in cases.items():
        assert V.compress(a) == want, f"{a} → {want}"


def test_3_EUI64とLinuxの答え():
    V = load("v6plan")
    assert V.eui64("52:54:00:12:34:56") == "5054:ff:fe12:3456"
    for r in json.loads((HERE.parent / "ll-linux.json").read_text(encoding="utf-8"))["results"]:
        assert V.link_local(r["mac"]) == r["addr"], f"{r['mac']} から Linux が作ったのは {r['addr']}"


def test_4_店と用途():
    V = load("v6plan")
    assert V.store_prefix(SITE, 0) == "2001:db8:4b00::/56"
    assert V.store_prefix(SITE, 12) == "2001:db8:4b00:c00::/56"
    assert V.store_prefix(SITE, 255) == "2001:db8:4b00:ff00::/56"
    assert V.segment_prefix(SITE, 12, "guest") == "2001:db8:4b00:c03::/64"
    assert V.segment_prefix(SITE, 0, "pos") == "2001:db8:4b00:1::/64"
    for bad in ((SITE, 256, "pos"), (SITE, -1, "pos"), (SITE, 1, "printer"), ("2001:db8::/32", 1, "pos")):
        try:
            V.segment_prefix(*bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad} は ValueError")


def test_5_どこのアドレスか():
    V = load("v6plan")
    assert V.locate(SITE, "2001:db8:4b00:c03::25") == (12, "guest")
    assert V.locate(SITE, "2001:db8:4b00:ff04:abcd::1") == (255, "iot")
    assert V.locate(SITE, "2001:db8:4b00:109::1") == (1, None)
    assert V.locate(SITE, "2001:db8:4b01::1") is None
