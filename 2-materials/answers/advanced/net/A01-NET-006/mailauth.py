"""メールの送り主の確かめ（SPF・DMARC）を判定する（A01-NET-006-H2 の模範解答）。

組織のドメインは、本物では Public Suffix List で決める。ここでは、短い一覧で代わりにする。
"""

import ipaddress

SUFFIX2 = {"co.jp", "ne.jp", "or.jp", "ac.jp", "go.jp", "co.uk", "com.au"}
QUAL = {"+": "pass", "-": "fail", "~": "softfail", "?": "neutral"}


def org_domain(domain):
    """組織のドメイン："mail.shop.example" → "shop.example"、"a.b.co.jp" → "b.co.jp"。"""
    labels = domain.lower().rstrip(".").split(".")
    n = 3 if ".".join(labels[-2:]) in SUFFIX2 else 2
    return ".".join(labels[-n:])


def spf_eval(domain, ip, lookup, _count=None):
    """SPF を判定する。lookup(domain) は TXT の SPF レコード（文字列か None）を返す関数。

    ip4・ip6・include・all と、修飾子（+ - ~ ?）を扱う。DNS を引く仕組み（include）が
    合わせて10回を超えたら "permerror"。どれにも当たらなければ "neutral"。
    """
    count = _count if _count is not None else [0]
    rec = lookup(domain)
    if rec is None or not rec.startswith("v=spf1"):
        return "none"
    addr = ipaddress.ip_address(ip)
    for term in rec.split()[1:]:
        q = term[0] if term[0] in QUAL else "+"
        mech = term[1:] if term[0] in QUAL else term
        if mech == "all":
            return QUAL[q]
        if mech.startswith(("ip4:", "ip6:")):
            net = ipaddress.ip_network(mech[4:], strict=False)
            if addr.version == net.version and addr in net:
                return QUAL[q]
        elif mech.startswith("include:"):
            count[0] += 1
            if count[0] > 10:
                return "permerror"
            r = spf_eval(mech[8:], ip, lookup, count)
            if r == "permerror":
                return "permerror"
            if r == "pass":
                return QUAL[q]
    return "neutral"


def parse_dmarc(txt):
    """DMARC のレコードを辞書にする。v=DMARC1 が最初、p が2番目に必要。"""
    tags = []
    for part in txt.split(";"):
        part = part.strip()
        if part:
            k, _, v = part.partition("=")
            tags.append((k.strip().lower(), v.strip()))
    if len(tags) < 2 or tags[0] != ("v", "DMARC1") or tags[1][0] != "p":
        raise ValueError("v=DMARC1 が最初、p が2番目にない")
    d = dict(tags)
    for k in ("p", "sp"):
        if k in d and d[k] not in ("none", "quarantine", "reject"):
            raise ValueError(f"{k} の値がおかしい：{d[k]}")
    pct = int(d.get("pct", 100))
    if not 0 <= pct <= 100:
        raise ValueError("pct は0〜100")
    return {"p": d["p"], "sp": d.get("sp", d["p"]), "adkim": d.get("adkim", "r"), "aspf": d.get("aspf", "r"),
            "pct": pct, "rua": d.get("rua")}


def aligned(a, b, mode="r"):
    a, b = a.lower().rstrip("."), b.lower().rstrip(".")
    return a == b if mode == "s" else org_domain(a) == org_domain(b)


def dmarc_eval(from_domain, spf, dkim, record):
    """spf は (結果, MAIL FROM のドメイン)、dkim は [(結果, d= のドメイン), ...]、record は parse_dmarc の辞書。"""
    spf_ok = spf[0] == "pass" and aligned(spf[1], from_domain, record["aspf"])
    dkim_ok = any(r == "pass" and aligned(d, from_domain, record["adkim"]) for r, d in dkim)
    passed = spf_ok or dkim_ok
    sub = from_domain.lower().rstrip(".") != org_domain(from_domain)
    policy = record["sp"] if sub else record["p"]
    return {"result": "pass" if passed else "fail", "spf_aligned": spf_ok, "dkim_aligned": dkim_ok,
            "policy": policy, "action": "none" if passed else policy}
