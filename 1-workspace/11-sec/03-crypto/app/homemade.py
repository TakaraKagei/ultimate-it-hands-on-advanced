"""会員システムの「自作の暗号」（山田さんが書いた。教材用にわざと穴を残してある）。

- 電話番号：決まった鍵との XOR で「暗号化」
- クーポン：AES の CTR モード。nonce は固定、改ざんの確認（認証）はない
- パスワード：SHA-256 を1回（salt なし）
- 電話番号で探すための索引：電話番号の SHA-256
"""

import base64
import hashlib
from itertools import cycle

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

KEY = b"komorebi2026"                                  # 鍵をコードに書いている
COUPON_KEY = hashlib.sha256(b"coupon-key-lab-only").digest()[:16]
COUPON_NONCE = bytes(16)                               # 毎回同じ


def xor_encrypt(text):
    return base64.b64encode(bytes(a ^ b for a, b in zip(text.encode(), cycle(KEY)))).decode()


def xor_decrypt(blob):
    return bytes(a ^ b for a, b in zip(base64.b64decode(blob), cycle(KEY))).decode()


def _ctr():
    return Cipher(algorithms.AES(COUPON_KEY), modes.CTR(COUPON_NONCE))


def coupon_encrypt(text):
    e = _ctr().encryptor()
    return base64.b64encode(e.update(text.encode()) + e.finalize()).decode()


def coupon_decrypt(blob):
    d = _ctr().decryptor()
    return (d.update(base64.b64decode(blob)) + d.finalize()).decode(errors="replace")


def redeem(blob):
    """クーポンを使う。読めて形が合えば受け付ける。{"ok", "discount"}"""
    try:
        fields = dict(part.split("=", 1) for part in coupon_decrypt(blob).split(";"))
        discount = int(fields["discount"])
    except (ValueError, KeyError):
        return {"ok": False, "discount": 0}
    return {"ok": 1 <= discount <= 99, "discount": discount}


def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


def check_password(pw, stored):
    return hash_password(pw) == stored


def phone_index(phone):
    return hashlib.sha256(phone.encode()).hexdigest()
