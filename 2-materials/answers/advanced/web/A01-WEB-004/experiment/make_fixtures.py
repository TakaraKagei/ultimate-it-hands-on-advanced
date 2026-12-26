"""チェック用の ID トークンを、OpenSSL で署名して作る（コンテナの中で動かす）。
秘密鍵はコンテナの /tmp の中だけで作り、ファイルとしては残さない。公開鍵（JWK）とトークンだけを出す。

    docker run --rm -v "$PWD:/repo" uitho-lab python3 /repo/2-materials/answers/advanced/web/A01-WEB-004/experiment/make_fixtures.py
"""

import base64
import hashlib
import hmac
import json
import re
import subprocess
from pathlib import Path

OUT = Path("/repo/2-materials/checks/06-web/04-oauth/tokens.json")
ISS, NOW = "http://127.0.0.1:9000", 1798200000


def b64(d):
    if not isinstance(d, bytes):
        d = json.dumps(d, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(d).decode().rstrip("=")


def run(args, data=None):
    return subprocess.run(args, input=data, capture_output=True, check=True).stdout


def main():
    run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", "/tmp/k.pem"])
    mod = run(["openssl", "rsa", "-in", "/tmp/k.pem", "-noout", "-modulus"]).decode().strip().split("=")[1]
    text = run(["openssl", "rsa", "-in", "/tmp/k.pem", "-noout", "-text"]).decode()
    e = int(re.search(r"publicExponent: (\d+)", text).group(1))
    n = bytes.fromhex(mod)
    jwk = {"kty": "RSA", "alg": "RS256", "use": "sig", "kid": "test-1", "n": b64(n), "e": b64(e.to_bytes(3, "big"))}

    def sign(claims, kid="test-1", header=None):
        h = header or {"alg": "RS256", "typ": "JWT", "kid": kid}
        si = (b64(h) + "." + b64(claims)).encode()
        sig = run(["openssl", "dgst", "-sha256", "-sign", "/tmp/k.pem"], si)
        return si.decode() + "." + b64(sig)

    base = {"iss": ISS, "sub": "alice", "aud": "shop-app", "iat": NOW, "exp": NOW + 600, "nonce": "n-123"}
    good = sign(base)
    evil = dict(base, sub="mallory")
    hs_in = b64({"alg": "HS256", "typ": "JWT", "kid": "test-1"}) + "." + b64(evil)
    tokens = {
        "valid": good,
        "aud_list": sign(dict(base, aud=["shop-app", "api"])),
        "other_aud": sign(dict(base, aud="other-app")),
        "other_iss": sign(dict(base, iss="http://127.0.0.1:9999")),
        "unknown_kid": sign(base, kid="old-0"),
        "tampered": good.split(".")[0] + "." + b64(evil) + "." + good.split(".")[2],
        "alg_none": b64({"alg": "none", "typ": "JWT"}) + "." + b64(evil) + ".",
        "hs256_public_key": hs_in + "." + b64(hmac.new(json.dumps(jwk).encode(), hs_in.encode(), hashlib.sha256).digest()),
        "future_iat": sign(dict(base, iat=NOW + 3600, exp=NOW + 4200)),
        "no_nonce": sign({k: v for k, v in base.items() if k != "nonce"}),
    }
    Path("/tmp/k.pem").unlink()
    OUT.write_text(json.dumps({"made_with": run(["openssl", "version"]).decode().strip(), "iss": ISS, "now": NOW,
                               "jwks": {"keys": [jwk]}, "tokens": tokens}, indent=1) + "\n")
    print("書きました：", OUT)


if __name__ == "__main__":
    main()
