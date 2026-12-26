"""A01-DEVOPS-003-H1 の模範解答：JWT（RS256）を、ライブラリを使わずに確かめる。"""

import base64
import hashlib
import hmac
import json

# SHA-256 の DigestInfo の前半（RFC 8017 の決まった並び）
SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def b64u_decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def decode(token):
    """(header, payload, 署名する部分のバイト列, 署名のバイト列)。形がおかしければ ValueError。"""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("malformed")
    h, p, s = parts
    try:
        return json.loads(b64u_decode(h)), json.loads(b64u_decode(p)), f"{h}.{p}".encode(), b64u_decode(s)
    except Exception as e:
        raise ValueError("malformed") from e


def jwk_key(jwk):
    """JWK（kty RSA）から (n, e) の整数。"""
    return int.from_bytes(b64u_decode(jwk["n"]), "big"), int.from_bytes(b64u_decode(jwk["e"]), "big")


def rsa_verify(n, e, msg, sig):
    """RSASSA-PKCS1-v1_5 と SHA-256 の署名を確かめる。
    署名を e 乗して n で割った余りを、鍵の長さのバイト列にし、00 01 FF…FF 00 DigestInfo ハッシュ と一致するか。"""
    k = (n.bit_length() + 7) // 8
    if len(sig) != k:
        return False
    s = int.from_bytes(sig, "big")
    if s >= n:
        return False
    em = pow(s, e, n).to_bytes(k, "big")
    t = SHA256_PREFIX + hashlib.sha256(msg).digest()
    expected = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    return hmac.compare_digest(em, expected)


def verify(token, jwks, now, issuer, audience, algs=("RS256",), leeway=60, min_bits=2048):
    """(True, "ok") か (False, 理由)。理由は確かめる順に
    malformed・alg（許した方式でない）・kid（鍵がない）・key_size・signature・iss・aud・exp・nbf。"""
    try:
        header, payload, signing_input, sig = decode(token)
    except ValueError:
        return False, "malformed"
    if header.get("alg") not in algs:
        return False, "alg"
    keys = {k["kid"]: k for k in jwks["keys"]}
    if header.get("kid") not in keys:
        return False, "kid"
    n, e = jwk_key(keys[header["kid"]])
    if n.bit_length() < min_bits:
        return False, "key_size"
    if not rsa_verify(n, e, signing_input, sig):
        return False, "signature"
    if payload.get("iss") != issuer:
        return False, "iss"
    aud = payload.get("aud")
    if audience not in (aud if isinstance(aud, list) else [aud]):
        return False, "aud"
    if not now < payload.get("exp", 0) + leeway:
        return False, "exp"
    if now + leeway < payload.get("nbf", 0):
        return False, "nbf"
    return True, "ok"
