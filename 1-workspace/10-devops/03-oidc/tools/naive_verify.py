"""山田さんの案 5 の確かめ方（危ない見本。まねしない）：ヘッダーの alg を信じて、その方式で確かめる。期限も見ない。"""

import base64
import hashlib
import hmac
import json
import subprocess
import tempfile


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def naive_verify(token, public_pem):
    h, p, s = token.split(".")
    alg = json.loads(b64d(h)).get("alg")
    if alg == "none":
        return True                                   # 「署名なし」と書いてあるので、そのまま信じる
    if alg == "HS256":
        mac = hmac.new(public_pem.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
        return hmac.compare_digest(mac, b64d(s))      # 手元にある鍵（公開鍵）を HMAC の鍵として使ってしまう
    with tempfile.NamedTemporaryFile("w", suffix=".pem") as k, tempfile.NamedTemporaryFile("wb") as sig:
        k.write(public_pem)
        k.flush()
        sig.write(b64d(s))
        sig.flush()
        r = subprocess.run(["openssl", "dgst", "-sha256", "-verify", k.name, "-signature", sig.name],
                           input=f"{h}.{p}".encode(), capture_output=True)
        return r.returncode == 0
