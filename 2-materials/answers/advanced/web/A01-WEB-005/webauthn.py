"""パスキー（WebAuthn）の、サービス側の確かめ（A01-WEB-005-H2 の模範解答）。"""

import base64
import hashlib
import json
import secrets
import struct

from lib import cbor, p256

FLAGS = {"UP": 0, "UV": 2, "BE": 3, "BS": 4, "AT": 6, "ED": 7}


class WebAuthnError(ValueError):
    pass


class CloneSuspected(WebAuthnError):
    pass


def b64url(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def b64url_decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def parse_client_data(raw):
    try:
        d = json.loads(raw)
    except ValueError as e:
        raise WebAuthnError("clientDataJSON を読めない") from e
    if not isinstance(d, dict):
        raise WebAuthnError("clientDataJSON を読めない")
    return d


def cose_to_key(k):
    if k.get(1) != 2 or k.get(3) != -7 or k.get(-1) != 1:
        raise WebAuthnError("ES256（P-256）の鍵ではない")
    x, y = k.get(-2), k.get(-3)
    if not (isinstance(x, bytes) and isinstance(y, bytes) and len(x) == len(y) == 32):
        raise WebAuthnError("鍵の x・y が32バイトではない")
    return int.from_bytes(x, "big"), int.from_bytes(y, "big")


def parse_auth_data(ad):
    if len(ad) < 37:
        raise WebAuthnError("authenticatorData は37バイト以上")
    flags_byte = ad[32]
    out = {"rp_id_hash": ad[:32], "flags": {k: bool(flags_byte >> b & 1) for k, b in FLAGS.items()},
           "sign_count": struct.unpack(">I", ad[33:37])[0], "cred_id": None, "public_key": None}
    if out["flags"]["AT"]:
        if len(ad) < 55:
            raise WebAuthnError("鍵の情報が足りない")
        n = struct.unpack(">H", ad[53:55])[0]
        out["cred_id"] = ad[55:55 + n]
        key, _ = cbor.decode(ad, 55 + n)
        out["public_key"] = cose_to_key(key)
    return out


class RelyingParty:
    def __init__(self, rp_id, origin, require_uv=False):
        self.rp_id, self.origin, self.require_uv = rp_id, origin, require_uv
        self.pending = set()
        self.creds = {}      # cred_id -> {"user", "pub", "sign_count"}

    def challenge(self):
        c = secrets.token_bytes(32)
        self.pending.add(c)
        return c

    def _common(self, client_data_json, auth_data, kind):
        c = parse_client_data(client_data_json)
        if c.get("type") != kind:
            raise WebAuthnError(f"type が {kind} ではない")
        try:
            ch = b64url_decode(c.get("challenge", ""))
        except ValueError as e:
            raise WebAuthnError("challenge を読めない") from e
        if ch not in self.pending:
            raise WebAuthnError("知らない（または使用済みの）challenge")
        self.pending.discard(ch)
        if c.get("origin") != self.origin:
            raise WebAuthnError(f"origin が違う：{c.get('origin')}")
        a = parse_auth_data(auth_data)
        if a["rp_id_hash"] != hashlib.sha256(self.rp_id.encode()).digest():
            raise WebAuthnError("rpIdHash が違う")
        if not a["flags"]["UP"]:
            raise WebAuthnError("UP（本人がそこにいる）が立っていない")
        if self.require_uv and not a["flags"]["UV"]:
            raise WebAuthnError("UV（本人の確認）が立っていない")
        if a["flags"]["BS"] and not a["flags"]["BE"]:
            raise WebAuthnError("BE がないのに BS が立っている")
        return a

    def register(self, user, client_data_json, auth_data):
        a = self._common(client_data_json, auth_data, "webauthn.create")
        if not a["flags"]["AT"] or a["cred_id"] is None:
            raise WebAuthnError("鍵の情報（AT）がない")
        if a["cred_id"] in self.creds:
            raise WebAuthnError("登録済みの鍵")
        self.creds[a["cred_id"]] = {"user": user, "pub": a["public_key"], "sign_count": a["sign_count"]}
        return a["cred_id"]

    def login(self, cred_id, client_data_json, auth_data, signature):
        rec = self.creds.get(cred_id)
        if rec is None:
            raise WebAuthnError("登録されていない鍵")
        a = self._common(client_data_json, auth_data, "webauthn.get")
        h = hashlib.sha256(client_data_json).digest()
        if not p256.verify(rec["pub"], auth_data + h, signature):
            raise WebAuthnError("署名が正しくない")
        new, old = a["sign_count"], rec["sign_count"]
        if (new or old) and new <= old:
            raise CloneSuspected(f"signCount が増えていない（{old} → {new}）。鍵が写された疑い")
        rec["sign_count"] = new
        return rec["user"]
