"""A01-WEB-004-H2 のチェック内容。トークンは OpenSSL で署名したもの（tokens.json）。"""

import json
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent
D = json.loads((HERE.parent / "tokens.json").read_text(encoding="utf-8"))
T, JWKS, ISS, NOW = D["tokens"], D["jwks"], D["iss"], D["now"]


def check(I, name, nonce="n-123", now=NOW + 100, expect=None):
    try:
        got = I.verify(T[name], JWKS, ISS, "shop-app", nonce, now)
    except I.InvalidToken:
        got = None
    assert (got is not None) == (expect is not None), f"{name}：{'受け付ける' if expect else 'はじく'}はず"
    if expect:
        assert got["sub"] == expect


def test_1_部品():
    I = load("idtoken")
    assert I.b64url_decode("eyJhIjoxfQ") == b'{"a":1}'
    n, e = I.jwk_to_key(JWKS["keys"][0])
    assert e == 65537 and n.bit_length() == 2048
    h, c, si, sig = I.decode(T["valid"])
    assert h["alg"] == "RS256" and c["sub"] == "alice" and len(sig) == 256 and si.count(b".") == 1
    try:
        I.decode("a.b")
    except I.InvalidToken:
        pass
    else:
        raise AssertionError("3つに分かれていなければ InvalidToken")
    assert issubclass(I.InvalidToken, ValueError)


def test_2_RS256の署名():
    I = load("idtoken")
    n, e = I.jwk_to_key(JWKS["keys"][0])
    h, c, si, sig = I.decode(T["valid"])
    assert I.rs256_verify(n, e, si, sig), "OpenSSL で署名したものを、正しいと言える"
    assert not I.rs256_verify(n, e, si + b"x", sig)
    assert not I.rs256_verify(n, e, si, sig[:-1] + bytes([sig[-1] ^ 1]))
    assert not I.rs256_verify(n, e, si, sig[1:])


def test_3_正しいトークン():
    I = load("idtoken")
    check(I, "valid", expect="alice")
    check(I, "aud_list", expect="alice")
    check(I, "valid", now=NOW + 650, expect="alice")   # 期限の60秒の猶予の中


def test_4_にせのトークン():
    I = load("idtoken")
    for name in ("tampered", "alg_none", "hs256_public_key", "unknown_kid"):
        check(I, name)


def test_5_中身の確かめ():
    I = load("idtoken")
    check(I, "other_aud")
    check(I, "other_iss")
    check(I, "future_iat")
    check(I, "no_nonce")
    check(I, "valid", nonce="n-999")
    check(I, "valid", nonce=None)
    check(I, "valid", now=NOW + 661)
