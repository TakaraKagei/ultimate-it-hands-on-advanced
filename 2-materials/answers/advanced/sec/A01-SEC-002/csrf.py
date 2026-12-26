"""A01-SEC-002-H2 の模範解答：サイトの判定・SameSite の決まり・CSRF トークン・Origin の確認。"""

import hashlib
import hmac
import ipaddress
from urllib.parse import urlsplit

SUFFIXES = {"com", "net", "jp", "co.jp", "example", "github.io"}   # 練習用の小さな「公開の接尾辞」の一覧


def site_of(url, suffixes=SUFFIXES):
    """(scheme, サイト)。サイトは「公開の接尾辞」＋その左の1つ（例：shop.komorebi.co.jp → komorebi.co.jp）。
    IP アドレスと、接尾辞に当たらない名前（localhost など）は、ホストそのもの。ポートは見ない。"""
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    try:
        ipaddress.ip_address(host)
        return p.scheme, host
    except ValueError:
        pass
    labels = host.split(".")
    for i in range(1, len(labels)):
        if ".".join(labels[i:]) in suffixes:
            return p.scheme, ".".join(labels[i - 1:])
    return p.scheme, host


def same_site(a, b, suffixes=SUFFIXES):
    """scheme とサイトが両方同じなら True（ポートとサブドメインは見ない）。"""
    return site_of(a, suffixes) == site_of(b, suffixes)


def cookie_sent(samesite, kind, from_url, to_url, suffixes=SUFFIXES):
    """ブラウザが Cookie を付けるか。kind は "navigate_get"（ページごとの GET の移動）・"form_post"・"subresource"（画像など）。
    Strict：同じサイトだけ。Lax：同じサイトか、別サイトからの navigate_get。None：いつでも。"""
    if same_site(from_url, to_url, suffixes) or samesite == "None":
        return True
    return samesite == "Lax" and kind == "navigate_get"


def make_token(key, sid):
    """ログイン（sid）と結びついたトークン：HMAC-SHA256 の16進。"""
    return hmac.new(key, sid.encode(), hashlib.sha256).hexdigest()


def check_token(key, sid, token):
    """同じ長さの時間で比べる（hmac.compare_digest）。sid か token が空なら False。"""
    return bool(sid and token) and hmac.compare_digest(make_token(key, sid), token)


def origin_ok(headers, allowed):
    """Origin が allowed にあれば True。Origin がない（または "null"）ときは、Sec-Fetch-Site が "same-origin" なら True。
    それ以外は False。headers のキーは大文字小文字を区別しない。"""
    h = {k.lower(): v for k, v in headers.items()}
    origin = h.get("origin")
    if origin and origin != "null":
        return origin in allowed
    return h.get("sec-fetch-site") == "same-origin"


def predict(rows, samesite="Lax", suffixes=SUFFIXES):
    """ブラウザで測った行（kind・from・to・original.cookie_sent があるもの）について、
    [(attack, from, 予想, 測った値)] を返す。"""
    out = []
    for r in rows:
        if "kind" in r and "cookie_sent" in r.get("original", {}):
            out.append((r["attack"], r["from"], cookie_sent(samesite, r["kind"], r["from"], r["to"], suffixes),
                        r["original"]["cookie_sent"]))
    return out
