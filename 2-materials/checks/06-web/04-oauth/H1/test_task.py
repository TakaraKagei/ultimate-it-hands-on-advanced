"""A01-WEB-004-H1 のチェック内容。"""

import re
from urllib.parse import parse_qs, urlparse

from helpers import load


def test_1_codeverifier():
    oc = load("oauthclient")
    vs = {oc.make_verifier() for _ in range(50)}
    assert len(vs) == 50, "毎回違う値"
    for v in vs:
        assert re.fullmatch(r"[A-Za-z0-9\-._~]{43,128}", v), v
    assert len(oc.make_verifier(96)) == 128


def test_2_S256():
    oc = load("oauthclient")
    # RFC 7636 の付録 B の例
    assert oc.challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
    for bad in ("short", "x" * 129, "a" * 42 + "!"):
        try:
            oc.challenge(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} は ValueError にする")


def test_3_ログインのURL():
    oc = load("oauthclient")
    url = oc.authorize_url("http://127.0.0.1:9000/authorize", "shop-app", "http://127.0.0.1:8001/callback",
                           "openid profile", "st-1", "n-1", "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")
    u = urlparse(url)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    assert u.path == "/authorize"
    assert q == {"response_type": "code", "client_id": "shop-app", "redirect_uri": "http://127.0.0.1:8001/callback",
                 "scope": "openid profile", "state": "st-1", "nonce": "n-1",
                 "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM", "code_challenge_method": "S256"}


def test_4_戻ってきたURL():
    oc = load("oauthclient")
    ok = "http://127.0.0.1:8001/callback?code=abc123&state=st-1"
    assert oc.parse_callback(ok, "st-1") == "abc123"
    for url, st in ((ok, "st-2"), ("http://127.0.0.1:8001/callback?code=abc123", "st-1"),
                    (ok, None), (ok, ""), ("http://127.0.0.1:8001/callback?state=st-1", "st-1")):
        try:
            oc.parse_callback(url, st)
        except ValueError:
            continue
        raise AssertionError(f"{url} を state {st!r} で受け付けてはいけない")
    try:
        oc.parse_callback("http://127.0.0.1:8001/callback?error=access_denied&state=st-1", "st-1")
    except PermissionError as e:
        assert "access_denied" in str(e)
    else:
        raise AssertionError("error があれば PermissionError")


def test_5_トークンのリクエスト():
    oc = load("oauthclient")
    assert oc.token_request("c1", "http://r", "shop-app", "v" * 43) == {
        "grant_type": "authorization_code", "code": "c1", "redirect_uri": "http://r", "client_id": "shop-app",
        "code_verifier": "v" * 43}
    assert oc.refresh_request("rt", "shop-app") == {"grant_type": "refresh_token", "refresh_token": "rt",
                                                    "client_id": "shop-app"}
