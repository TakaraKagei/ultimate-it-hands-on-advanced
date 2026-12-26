"""A01-WEB-005-H2 のチェック内容。署名は OpenSSL の P-256 の鍵で作ったもの（passkey.json）。"""

import base64
import json
from pathlib import Path

from helpers import load

HERE = Path(__file__).resolve().parent
D = json.loads((HERE.parent / "passkey.json").read_text(encoding="utf-8"))


def raw(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def rp(W, uv=False):
    r = W.RelyingParty(D["rp_id"], D["origin"], require_uv=uv)
    r.pending.add(raw(D["challenge_reg"]))
    cid = r.register("alice", raw(D["register"]["client_data"]), raw(D["register"]["auth_data"]))
    return r, cid


def login(W, r, cid, a):
    r.pending.add(raw(D["challenge_get"]))
    return r.login(cid, raw(a["client_data"]), raw(a["auth_data"]), raw(a["signature"]))


def rejected(fn, exc):
    try:
        fn()
    except exc:
        return True
    return False


def test_1_読む():
    W = load("webauthn")
    a = W.parse_auth_data(raw(D["register"]["auth_data"]))
    assert a["flags"] == {"UP": True, "UV": True, "BE": False, "BS": False, "AT": True, "ED": False}
    assert a["sign_count"] == 0 and a["cred_id"] == raw(D["cred_id"])
    assert a["public_key"] == (int(D["x"], 16), int(D["y"], 16))
    b = W.parse_auth_data(raw(D["login"][1]["auth_data"]))
    assert b["sign_count"] == 2 and b["cred_id"] is None and b["flags"]["UP"] and not b["flags"]["AT"]
    c = W.parse_client_data(raw(D["login"][0]["client_data"]))
    assert c["type"] == "webauthn.get" and c["origin"] == D["origin"]
    assert issubclass(W.CloneSuspected, W.WebAuthnError) and issubclass(W.WebAuthnError, ValueError)
    assert rejected(lambda: W.parse_auth_data(b"\x00" * 36), W.WebAuthnError)
    assert rejected(lambda: W.cose_to_key({1: 2, 3: -257, -1: 1, -2: b"x" * 32, -3: b"y" * 32}), W.WebAuthnError)


def test_2_登録():
    W = load("webauthn")
    r, cid = rp(W)
    assert cid == raw(D["cred_id"]) and r.creds[cid]["user"] == "alice" and r.creds[cid]["sign_count"] == 0
    assert raw(D["challenge_reg"]) not in r.pending, "使った challenge は消す"
    for name, x in D["register_bad"].items():
        r2 = W.RelyingParty(D["rp_id"], D["origin"])
        r2.pending.add(raw(D["challenge_reg"]))
        assert rejected(lambda: r2.register("alice", raw(x["client_data"]), raw(x["auth_data"])), W.WebAuthnError), name
    c = W.RelyingParty(D["rp_id"], D["origin"]).challenge()
    assert isinstance(c, bytes) and len(c) >= 16


def test_3_ログイン():
    W = load("webauthn")
    r, cid = rp(W)
    assert login(W, r, cid, D["login"][0]) == "alice"
    assert login(W, r, cid, D["login"][1]) == "alice"
    assert r.creds[cid]["sign_count"] == 2
    a = D["login"][1]
    assert rejected(lambda: r.login(cid, raw(a["client_data"]), raw(a["auth_data"]), raw(a["signature"])),
                    W.WebAuthnError), "challenge を使い回させない"


def test_4_にせのログイン():
    W = load("webauthn")
    for name in ("wrong_origin", "wrong_type", "no_up", "tampered"):
        r, cid = rp(W)
        login(W, r, cid, D["login"][0])
        login(W, r, cid, D["login"][1])
        assert rejected(lambda: login(W, r, cid, D["login_bad"][name]), W.WebAuthnError), name
    r, cid = rp(W)
    assert rejected(lambda: login(W, r, b"unknown", D["login"][0]), W.WebAuthnError)


def test_5_UVと写された鍵():
    W = load("webauthn")
    r, cid = rp(W, uv=True)
    assert rejected(lambda: login(W, r, cid, D["login_bad"]["no_uv"]), W.WebAuthnError)
    r, cid = rp(W)
    assert login(W, r, cid, D["login_bad"]["no_uv"]) == "alice", "UV を求めないなら通す"
    r, cid = rp(W)
    login(W, r, cid, D["login"][0])
    login(W, r, cid, D["login"][1])
    assert rejected(lambda: login(W, r, cid, D["login_bad"]["same_count"]), W.CloneSuspected)
    assert login(W, r, cid, D["login_ok_after"]) == "alice"
