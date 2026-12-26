"""A01-DEVOPS-003-H1 のチェック内容。fixtures/tokens.json は、openssl で本当に署名したトークンと、openssl の判定。"""

import json

from helpers import TARGET, load

D = json.loads((TARGET / "fixtures" / "tokens.json").read_text())
ISS = "https://token.actions.githubusercontent.com"


def test_1_読む():
    j = load("jwt_verify")
    h, p, si, sig = j.decode(D["cases"]["main"]["token"])
    assert h["alg"] == "RS256" and p["sub"] == "repo:komorebi/shop:ref:refs/heads/main"
    assert len(sig) == 256 and si.count(b".") == 1
    n, e = j.jwk_key(D["jwks"]["keys"][0])
    assert e == 65537 and n.bit_length() == 2048
    try:
        j.decode("abc.def")
        assert False, "3 つに分かれないものは ValueError"
    except ValueError:
        pass


def test_2_署名_opensslと同じ判定():
    j = load("jwt_verify")
    keys = {k["kid"]: j.jwk_key(k) for k in D["jwks"]["keys"]}
    for c, v in D["cases"].items():
        if v["sts"]["signature"] == "not-checked":
            continue
        h, _, si, sig = j.decode(v["token"])
        mine = j.rsa_verify(*keys[h["kid"]], si, sig)
        assert mine == (v["sts"]["signature"] == "ok"), f"{c}：openssl は {v['sts']['signature']}"


def test_3_全部の確かめ():
    j = load("jwt_verify")
    want = {"main": "ok", "env_prod": "ok", "feature": "ok", "other_repo": "ok", "expired": "exp", "leeway": "ok",
            "not_yet": "nbf", "wrong_aud": "aud", "fake_iss": "iss", "rotated_k2": "ok", "unknown_key": "signature",
            "tampered": "signature", "alg_none": "alg", "hs256_confusion": "alg"}
    for c, w in want.items():
        assert j.verify(D["cases"][c]["token"], D["jwks"], D["now"], ISS, "sts.amazonaws.com")[1] == w, c
    assert j.verify(D["cases"]["leeway"]["token"], D["jwks"], D["now"], ISS, "sts.amazonaws.com", leeway=0) == (False, "exp")
    only_k1 = {"keys": [k for k in D["jwks"]["keys"] if k["kid"] == "k1"]}
    assert j.verify(D["cases"]["rotated_k2"]["token"], only_k1, D["now"], ISS, "sts.amazonaws.com") == (False, "kid")
    assert j.verify("x.y", D["jwks"], D["now"], ISS, "sts.amazonaws.com") == (False, "malformed")
