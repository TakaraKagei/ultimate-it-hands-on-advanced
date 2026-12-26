"""ブラウザと、パスキーを持つ端末（認証器）のまね（練習用）。鍵はメモリの中だけに置く。

Browser.create / Browser.get は、本物のブラウザと同じように、
  - clientDataJSON の origin に「今開いているページの origin」を入れる（ページが決めることはできない）
  - rp_id が、ページのホスト名と同じか、その親のドメインでなければ断る
Authenticator は、rp_id ごとに鍵を分けてしまい、署名のたびに signCount を1つ増やす。
"""

import copy
import hashlib
import json
import secrets
import struct
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib import cbor, p256  # noqa: E402


def b64url(b):
    import base64
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


class Authenticator:
    def __init__(self, uv=True):
        self.uv = uv
        self.creds = {}      # rp_id -> {cred_id: {"d", "user", "count"}}

    def make_credential(self, rp_id, user):
        d, (x, y) = p256.keygen()
        cid = secrets.token_bytes(16)
        self.creds.setdefault(rp_id, {})[cid] = {"d": d, "user": user, "count": 0}
        cose = cbor.encode({1: 2, 3: -7, -1: 1, -2: x.to_bytes(32, "big"), -3: y.to_bytes(32, "big")})
        flags = 0x01 | (0x04 if self.uv else 0) | 0x40
        return (hashlib.sha256(rp_id.encode()).digest() + bytes([flags]) + struct.pack(">I", 0) +
                b"\x00" * 16 + struct.pack(">H", len(cid)) + cid + cose), cid

    def get_assertion(self, rp_id, client_hash):
        mine = self.creds.get(rp_id)
        if not mine:
            raise LookupError(f"{rp_id} のパスキーは、この端末にない")
        cid, c = next(iter(mine.items()))
        c["count"] += 1
        flags = 0x01 | (0x04 if self.uv else 0)
        ad = hashlib.sha256(rp_id.encode()).digest() + bytes([flags]) + struct.pack(">I", c["count"])
        return cid, ad, p256.sign(c["d"], ad + client_hash)

    def clone(self):
        """鍵ごと写した、もう1台（攻撃者が写せたと仮定する）。"""
        other = Authenticator(self.uv)
        other.creds = copy.deepcopy(self.creds)
        return other


class Browser:
    def __init__(self, authenticator):
        self.auth = authenticator

    @staticmethod
    def _check_rp(origin, rp_id):
        host = urlparse(origin).hostname or ""
        if not (host == rp_id or host.endswith("." + rp_id)):
            raise PermissionError(f"このページ（{host}）は、rp_id {rp_id} を使えない")

    def _client_data(self, kind, challenge, origin):
        return json.dumps({"type": kind, "challenge": b64url(challenge), "origin": origin,
                           "crossOrigin": False}, separators=(",", ":")).encode()

    def create(self, origin, rp_id, challenge, user):
        self._check_rp(origin, rp_id)
        cd = self._client_data("webauthn.create", challenge, origin)
        ad, _ = self.auth.make_credential(rp_id, user)
        return cd, ad

    def get(self, origin, rp_id, challenge):
        self._check_rp(origin, rp_id)
        cd = self._client_data("webauthn.get", challenge, origin)
        cid, ad, sig = self.auth.get_assertion(rp_id, hashlib.sha256(cd).digest())
        return cid, cd, ad, sig
