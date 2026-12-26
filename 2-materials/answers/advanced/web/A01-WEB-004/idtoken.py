"""ID トークン（JWT、RS256）を確かめる（A01-WEB-004-H2 の模範解答）。"""

import base64
import hashlib
import hmac
import json

SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


class InvalidToken(ValueError):
    pass


def b64url_decode(s):
    if isinstance(s, str):
        s = s.encode()
    return base64.urlsafe_b64decode(s + b"=" * (-len(s) % 4))


def jwk_to_key(jwk):
    if jwk.get("kty") != "RSA":
        raise InvalidToken("RSA の鍵ではない")
    return int.from_bytes(b64url_decode(jwk["n"]), "big"), int.from_bytes(b64url_decode(jwk["e"]), "big")


def rs256_verify(n, e, signing_input, signature):
    """RSASSA-PKCS1-v1_5 と SHA-256 で、署名が正しいか。"""
    k = (n.bit_length() + 7) // 8
    if len(signature) != k:
        return False
    s = int.from_bytes(signature, "big")
    if s >= n:
        return False
    em = pow(s, e, n).to_bytes(k, "big")
    t = SHA256_PREFIX + hashlib.sha256(signing_input).digest()
    expected = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    return k - len(t) - 3 >= 8 and hmac.compare_digest(em, expected)


def decode(token):
    """(ヘッダー, 中身, 署名する部分, 署名) を返す。形がおかしければ InvalidToken。"""
    parts = token.split(".")
    if len(parts) != 3:
        raise InvalidToken("JWT は . で区切った3つの部分")
    try:
        header = json.loads(b64url_decode(parts[0]))
        claims = json.loads(b64url_decode(parts[1]))
        sig = b64url_decode(parts[2])
    except ValueError as ex:
        raise InvalidToken("JWT を読めない") from ex
    return header, claims, (parts[0] + "." + parts[1]).encode(), sig


def verify(token, jwks, issuer, client_id, nonce, now, leeway=60):
    header, claims, signing_input, sig = decode(token)
    if header.get("alg") != "RS256":
        raise InvalidToken(f"アルゴリズム {header.get('alg')!r} は受け付けない（RS256 だけ）")
    keys = [k for k in jwks["keys"] if k.get("kid") == header.get("kid")]
    if not keys:
        raise InvalidToken("kid に合う鍵がない")
    n, e = jwk_to_key(keys[0])
    if not rs256_verify(n, e, signing_input, sig):
        raise InvalidToken("署名が正しくない")
    if claims.get("iss") != issuer:
        raise InvalidToken("iss が違う")
    aud = claims.get("aud")
    auds = aud if isinstance(aud, list) else [aud]
    if client_id not in auds:
        raise InvalidToken("aud にこのアプリが入っていない")
    if not isinstance(claims.get("exp"), (int, float)) or now >= claims["exp"] + leeway:
        raise InvalidToken("期限切れ")
    if not isinstance(claims.get("iat"), (int, float)) or claims["iat"] > now + leeway:
        raise InvalidToken("iat が未来")
    if nonce is None or claims.get("nonce") != nonce:
        raise InvalidToken("nonce が違う（使い回しかもしれない）")
    return claims
