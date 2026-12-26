"""A01-NET-003-H2 のチェック内容。証明書の辞書は、ssl の getpeercert() が返す形をまねて作ったもの。"""

import ssl

from helpers import load

NOW = ssl.cert_time_to_seconds("Dec 25 12:00:00 2026 GMT")


def cert(cn="store-001", ou="stores", before="Dec  1 00:00:00 2026 GMT", after="Mar  1 00:00:00 2027 GMT", san=()):
    subject = [(("organizationName", "Cafe Shop"),)]
    if ou:
        subject.append((("organizationalUnitName", ou),))
    subject.append((("commonName", cn),))
    d = {"subject": tuple(subject), "issuer": ((("commonName", "Cafe Shop Root CA"),),),
         "notBefore": before, "notAfter": after}
    if san:
        d["subjectAltName"] = tuple(san)
    return d


def test_1_設定():
    M = load("mtls")
    s = M.server_context()
    assert s.verify_mode == ssl.CERT_REQUIRED, "端末の証明書を必ず求める"
    assert s.minimum_version == ssl.TLSVersion.TLSv1_3
    c = M.client_context()
    assert c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname is True, "サーバーの証明書と名前を必ず確かめる"
    assert c.minimum_version == ssl.TLSVersion.TLSv1_3


def test_2_名前を取り出す():
    M = load("mtls")
    who = M.identity(cert(san=(("DNS", "orders.shop.test"), ("IP Address", "127.0.0.1"))))
    assert who == {"cn": "store-001", "ou": "stores", "o": "Cafe Shop", "san": ["orders.shop.test", "127.0.0.1"]}
    assert M.identity({}) is None and M.identity(None) is None
    assert M.identity(cert(ou=None))["ou"] is None


def test_3_期限():
    M = load("mtls")
    assert round(M.days_left(cert(), NOW), 1) == 65.5
    assert M.days_left(cert(after="Dec 24 12:00:00 2026 GMT"), NOW) == -1


def test_4_許可するか():
    M = load("mtls")
    allowed = {"store-001", "store-002"}
    assert M.authorize(cert(), allowed, NOW) == (True, "store-001")
    assert M.authorize({}, allowed, NOW) == (False, "no_cert")
    assert M.authorize(cert(before="Jan  1 00:00:00 2027 GMT"), allowed, NOW) == (False, "not_yet_valid")
    assert M.authorize(cert(after="Dec 25 11:59:59 2026 GMT"), allowed, NOW) == (False, "expired")
    assert M.authorize(cert(ou="staff"), allowed, NOW) == (False, "not_store")
    assert M.authorize(cert(cn="store-009"), allowed, NOW) == (False, "unknown_store")
    assert M.authorize(cert(cn="store-002", after="Dec  1 00:00:00 2026 GMT"), allowed, NOW) == (False, "expired"), \
        "期限切れは、店の名前より先に調べる"
