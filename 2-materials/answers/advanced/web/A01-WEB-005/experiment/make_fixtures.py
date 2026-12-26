"""チェック用のパスキーのデータを、OpenSSL の P-256 の鍵と署名で作る（コンテナの中で動かす）。
秘密鍵はコンテナの /tmp の中だけで作り、ファイルとしては残さない。

    docker run --rm -v "$PWD:/repo" uitho-lab python3 /repo/2-materials/answers/advanced/web/A01-WEB-005/experiment/make_fixtures.py
"""

import base64
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "/repo/1-workspace/06-web/05-passkey")
from lib import cbor  # noqa: E402

OUT = Path("/repo/2-materials/checks/06-web/05-passkey/passkey.json")
RP, ORIGIN = "shop.example", "https://shop.example"


def run(args, data=None):
    return subprocess.run(args, input=data, capture_output=True, check=True).stdout


def b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def cd(kind, ch, origin=ORIGIN):
    return json.dumps({"type": kind, "challenge": b64(ch), "origin": origin, "crossOrigin": False},
                      separators=(",", ":")).encode()


def main():
    run(["openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", "/tmp/ec.pem"])
    der = run(["openssl", "ec", "-in", "/tmp/ec.pem", "-pubout", "-outform", "DER"])
    x, y = der[-64:-32], der[-32:]
    cose = cbor.encode({1: 2, 3: -7, -1: 1, -2: x, -3: y})
    cid = bytes(range(16))
    rph = hashlib.sha256(RP.encode()).digest()

    def reg_ad(flags=0x45, rp_hash=rph):
        return rp_hash + bytes([flags]) + struct.pack(">I", 0) + b"\x00" * 16 + struct.pack(">H", 16) + cid + cose

    def assertion(count, flags=0x05, origin=ORIGIN, kind="webauthn.get", ch=b"\x22" * 32, rp_hash=rph):
        ad = rp_hash + bytes([flags]) + struct.pack(">I", count)
        c = cd(kind, ch, origin)
        sig = run(["openssl", "dgst", "-sha256", "-sign", "/tmp/ec.pem"], ad + hashlib.sha256(c).digest())
        return {"client_data": b64(c), "auth_data": b64(ad), "signature": b64(sig)}

    ch_reg, ch_get = b"\x11" * 32, b"\x22" * 32
    data = {
        "made_with": run(["openssl", "version"]).decode().strip(), "rp_id": RP, "origin": ORIGIN,
        "challenge_reg": b64(ch_reg), "challenge_get": b64(ch_get), "cred_id": b64(cid),
        "x": x.hex(), "y": y.hex(),
        "register": {"client_data": b64(cd("webauthn.create", ch_reg)), "auth_data": b64(reg_ad())},
        "register_bad": {
            "wrong_type": {"client_data": b64(cd("webauthn.get", ch_reg)), "auth_data": b64(reg_ad())},
            "wrong_origin": {"client_data": b64(cd("webauthn.create", ch_reg, "https://shop-example.login.test")),
                             "auth_data": b64(reg_ad())},
            "wrong_rp": {"client_data": b64(cd("webauthn.create", ch_reg)),
                         "auth_data": b64(reg_ad(rp_hash=hashlib.sha256(b"shop-example.login.test").digest()))},
            "no_up": {"client_data": b64(cd("webauthn.create", ch_reg)), "auth_data": b64(reg_ad(flags=0x44))},
            "other_challenge": {"client_data": b64(cd("webauthn.create", b"\x33" * 32)), "auth_data": b64(reg_ad())},
        },
        "login": [assertion(1), assertion(2)],
        "login_bad": {
            "same_count": assertion(2),
            "wrong_origin": assertion(3, origin="https://shop-example.login.test"),
            "wrong_type": assertion(3, kind="webauthn.create"),
            "no_up": assertion(3, flags=0x04),
            "no_uv": assertion(3, flags=0x01),
        },
    }
    tampered = dict(assertion(3))
    ad = bytearray(base64.urlsafe_b64decode(tampered["auth_data"] + "=="))
    ad[36] ^= 0x05
    tampered["auth_data"] = b64(bytes(ad))
    data["login_bad"]["tampered"] = tampered
    data["login_ok_after"] = assertion(5)
    Path("/tmp/ec.pem").unlink()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    print("書きました：", OUT)


if __name__ == "__main__":
    main()
