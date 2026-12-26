"""A01-SEC-003-H1 の模範解答：認証付きの暗号（AES-GCM）と、封筒暗号（DEK を KEK で包む）。"""

import base64
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE = 12


def new_key():
    return secrets.token_bytes(32)


def seal(key, plaintext, aad):
    """nonce（毎回ランダムな 12 バイト）＋暗号文とタグ。"""
    nonce = secrets.token_bytes(NONCE)
    return nonce + AESGCM(key).encrypt(nonce, plaintext, aad)


def unseal(key, blob, aad):
    """改ざん・鍵違い・aad 違いは ValueError。"""
    if len(blob) < NONCE + 16:
        raise ValueError("短すぎる")
    try:
        return AESGCM(key).decrypt(blob[:NONCE], blob[NONCE:], aad)
    except InvalidTag:
        raise ValueError("確かめられない（改ざん・鍵違い・aad 違い）") from None


def _b(x):
    return base64.b64encode(x).decode()


def encrypt_record(keyring, kid, record_id, text):
    """レコードごとに新しい DEK で中身を暗号化し、DEK を keyring[kid]（KEK）で包む。
    aad：中身は record_id、DEK は "dek:" + record_id（どちらも bytes にして）。"""
    dek = new_key()
    return {"kid": kid, "dek": _b(seal(keyring[kid], dek, b"dek:" + record_id.encode())),
            "data": _b(seal(dek, text.encode(), record_id.encode()))}


def decrypt_record(keyring, rec, record_id):
    dek = unseal(keyring[rec["kid"]], base64.b64decode(rec["dek"]), b"dek:" + record_id.encode())
    return unseal(dek, base64.b64decode(rec["data"]), record_id.encode()).decode()


def rotate(keyring, new_kid, records):
    """{id: rec} のすべての DEK を keyring[new_kid] で包み直した、新しい辞書。data は変えない。
    すでに new_kid のものは、そのまま。"""
    out = {}
    for rid, rec in records.items():
        if rec["kid"] == new_kid:
            out[rid] = dict(rec)
            continue
        aad = b"dek:" + rid.encode()
        dek = unseal(keyring[rec["kid"]], base64.b64decode(rec["dek"]), aad)
        out[rid] = {"kid": new_kid, "dek": _b(seal(keyring[new_kid], dek, aad)), "data": rec["data"]}
    return out


def keystream_attack(known_ct, known_pt, target_ct):
    """同じ鍵の流れ（XOR・nonce を使い回した CTR）で暗号化された target を、知っている1組から読む。
    読めるのは known と重なる長さまで。"""
    stream = bytes(a ^ b for a, b in zip(known_ct, known_pt))
    return bytes(a ^ b for a, b in zip(target_ct, stream))
