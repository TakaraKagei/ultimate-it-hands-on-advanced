"""黒田さんが直した版（教材用）。鍵は引数で受け取り、コードには書かない。

- 電話番号・クーポン：AES-GCM（認証付きの暗号）。nonce は毎回ランダムな 12 バイト。AAD に会員の id を入れる
- パスワード：scrypt（OWASP の例：N=2^17, r=8, p=1）。salt は1人ずつ
- 電話番号の索引：鍵付きの HMAC（鍵を知らないと、番号を総当たりできない）
"""

import base64
import hashlib
import hmac
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def seal(key, text, aad):
    nonce = os.urandom(12)
    return base64.b64encode(nonce + AESGCM(key).encrypt(nonce, text.encode(), aad.encode())).decode()


def unseal(key, blob, aad):
    raw = base64.b64decode(blob)
    try:
        return AESGCM(key).decrypt(raw[:12], raw[12:], aad.encode()).decode()
    except InvalidTag:
        raise ValueError("改ざんされたか、鍵・会員が違う") from None


def redeem(key, blob, member_id):
    try:
        fields = dict(part.split("=", 1) for part in unseal(key, blob, member_id).split(";"))
        discount = int(fields["discount"])
    except (ValueError, KeyError):
        return {"ok": False, "discount": 0}
    return {"ok": 1 <= discount <= 99, "discount": discount}


N, R, P = 2 ** 17, 8, 1


def hash_password(pw, n=N, r=R, p=P):
    salt = os.urandom(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=n, r=r, p=p, maxmem=256 * 1024 * 1024, dklen=32)
    return f"scrypt${n}${r}${p}${base64.b64encode(salt).decode()}${base64.b64encode(h).decode()}"


def check_password(pw, stored):
    _, n, r, p, salt, h = stored.split("$")
    got = hashlib.scrypt(pw.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p),
                         maxmem=256 * 1024 * 1024, dklen=32)
    return hmac.compare_digest(got, base64.b64decode(h))


def phone_index(index_key, phone):
    return hmac.new(index_key, phone.encode(), hashlib.sha256).hexdigest()
