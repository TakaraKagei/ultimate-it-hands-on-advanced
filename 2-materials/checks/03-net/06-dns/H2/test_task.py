"""A01-NET-006-H2 のチェック内容。"""

from helpers import load

RECS = {
    "shop.example": "v=spf1 ip4:192.0.2.0/24 include:_spf.mailer.example -all",
    "_spf.mailer.example": "v=spf1 ip4:198.51.100.10 ip6:2001:db8::/32 ~all",
    "soft.example": "v=spf1 ?ip4:203.0.113.5 ~all",
    "loop.example": "v=spf1 include:loop.example -all",
    "nothing.example": "v=spf1 ip4:192.0.2.1",
}


def test_1_組織のドメイン():
    M = load("mailauth")
    assert M.org_domain("mail.shop.example") == "shop.example"
    assert M.org_domain("A.B.Shop.Co.JP.") == "shop.co.jp"
    assert M.org_domain("shop.example") == "shop.example"


def test_2_SPF():
    M = load("mailauth")
    look = RECS.get
    assert M.spf_eval("shop.example", "192.0.2.7", look) == "pass"
    assert M.spf_eval("shop.example", "198.51.100.10", look) == "pass", "include 先で pass なら pass"
    assert M.spf_eval("shop.example", "2001:db8::25", look) == "pass"
    assert M.spf_eval("shop.example", "203.0.113.1", look) == "fail", "include 先の ~all は、元の判定に使わない"
    assert M.spf_eval("soft.example", "203.0.113.5", look) == "neutral"
    assert M.spf_eval("soft.example", "203.0.113.6", look) == "softfail"
    assert M.spf_eval("nothing.example", "203.0.113.6", look) == "neutral", "all がなければ neutral"
    assert M.spf_eval("unknown.example", "192.0.2.7", look) == "none"
    assert M.spf_eval("loop.example", "192.0.2.7", look) == "permerror", "include が10回を超えたら permerror"


def test_3_DMARCのレコード():
    M = load("mailauth")
    r = M.parse_dmarc("v=DMARC1; p=reject; rua=mailto:r@shop.example")
    assert r == {"p": "reject", "sp": "reject", "adkim": "r", "aspf": "r", "pct": 100, "rua": "mailto:r@shop.example"}
    r = M.parse_dmarc("v=DMARC1;p=quarantine;sp=none;adkim=s;pct=50")
    assert (r["p"], r["sp"], r["adkim"], r["aspf"], r["pct"]) == ("quarantine", "none", "s", "r", 50)
    for bad in ("p=reject; v=DMARC1", "v=DMARC1; rua=mailto:x@y", "v=DMARC1; p=block", "v=DMARC1; p=none; pct=150"):
        try:
            M.parse_dmarc(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} は ValueError")


def test_4_DMARCの判定():
    M = load("mailauth")
    rec = M.parse_dmarc("v=DMARC1; p=reject; sp=quarantine")
    r = M.dmarc_eval("shop.example", ("pass", "bounce.shop.example"), [], rec)
    assert r == {"result": "pass", "spf_aligned": True, "dkim_aligned": False, "policy": "reject", "action": "none"}, \
        "relaxed では、組織のドメインが同じならそろっている"
    r = M.dmarc_eval("shop.example", ("pass", "mailer.example"), [("pass", "mailer.example")], rec)
    assert r["result"] == "fail" and r["action"] == "reject", "SPF も DKIM も pass だが、From とそろっていない"
    r = M.dmarc_eval("shop.example", ("fail", "shop.example"), [("fail", "mailer.example"), ("pass", "shop.example")], rec)
    assert r["result"] == "pass" and r["dkim_aligned"]
    r = M.dmarc_eval("news.shop.example", ("softfail", "news.shop.example"), [], rec)
    assert r["policy"] == "quarantine" and r["action"] == "quarantine", "サブドメインは sp"
    strict = M.parse_dmarc("v=DMARC1; p=reject; aspf=s")
    assert M.dmarc_eval("shop.example", ("pass", "bounce.shop.example"), [], strict)["result"] == "fail"
