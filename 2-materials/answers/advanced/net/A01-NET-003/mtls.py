"""店の端末を、クライアント証明書で確かめる（A01-NET-003-H2 の模範解答）。"""

import ssl
import time


def server_context(cert=None, key=None, ca=None):
    """TLS 1.3 だけ・クライアント証明書が必須のサーバーの設定。ファイルが渡されたら読む。"""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_mode = ssl.CERT_REQUIRED
    if cert:
        ctx.load_cert_chain(cert, key)
    if ca:
        ctx.load_verify_locations(ca)
    return ctx


def client_context(ca=None, cert=None, key=None):
    """サーバーの証明書と名前を必ず確かめる、端末の設定。端末の証明書があれば出す。"""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)        # check_hostname と CERT_REQUIRED が最初から有効
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    if ca:
        ctx.load_verify_locations(ca)
    if cert:
        ctx.load_cert_chain(cert, key)
    return ctx


def identity(peercert):
    """getpeercert() の辞書から {"cn", "ou", "o", "san"} を取り出す。証明書がなければ None。"""
    if not peercert:
        return None
    subject = {k: v for rdn in peercert.get("subject", ()) for k, v in rdn}
    return {"cn": subject.get("commonName"), "ou": subject.get("organizationalUnitName"),
            "o": subject.get("organizationName"),
            "san": [v for _k, v in peercert.get("subjectAltName", ())]}


def days_left(peercert, now=None):
    """期限まで残り何日か（過ぎていれば負）。"""
    now = time.time() if now is None else now
    return (ssl.cert_time_to_seconds(peercert["notAfter"]) - now) / 86400


def authorize(peercert, allowed, now=None):
    """(許可するか, 理由) を返す。理由は no_cert・not_yet_valid・expired・not_store・unknown_store、許可なら店の名前。"""
    now = time.time() if now is None else now
    who = identity(peercert)
    if who is None:
        return False, "no_cert"
    if ssl.cert_time_to_seconds(peercert["notBefore"]) > now:
        return False, "not_yet_valid"
    if days_left(peercert, now) < 0:
        return False, "expired"
    if who["ou"] != "stores":
        return False, "not_store"
    if who["cn"] not in allowed:
        return False, "unknown_store"
    return True, who["cn"]
