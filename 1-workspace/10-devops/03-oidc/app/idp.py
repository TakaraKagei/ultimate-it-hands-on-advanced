"""10-03 の実験の「トークンを発行する側」（GitHub の OIDC の発行者のかわり。教材用）。

起動すると openssl で RSA の鍵を 2 つ（k1・k2）作り、次を返す。
  /.well-known/openid-configuration ・ /jwks（公開鍵の n と e）・ /pem/<kid>（公開鍵の PEM）
  /token?case=<名前>  決まった中身の JWT を、openssl で本当に署名して返す（攻撃の見本も含む）
"""

import base64
import hashlib
import hmac
import json
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ISS = "https://token.actions.githubusercontent.com"
NOW = 1798250400  # 教材の「今」（2026-12-26 12:00 JST）。期限の確かめに使う
KEYS = {}


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def run(*cmd, data=None):
    return subprocess.run(cmd, input=data, capture_output=True, check=True).stdout


def make_key(name):
    run("openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", f"/tmp/{name}.pem")
    run("openssl", "pkey", "-in", f"/tmp/{name}.pem", "-pubout", "-out", f"/tmp/{name}.pub")
    txt = run("openssl", "rsa", "-in", f"/tmp/{name}.pem", "-noout", "-modulus").decode()
    n = int(txt.split("=")[1], 16)
    return {"n": n, "e": 65537, "pem": open(f"/tmp/{name}.pub").read()}


for kid in ("k1", "k2", "evil"):
    KEYS[kid] = make_key(kid)


def claims(sub="repo:komorebi/shop:ref:refs/heads/main", aud="sts.amazonaws.com", iat=NOW - 60, ttl=900, **extra):
    c = {"iss": ISS, "aud": aud, "sub": sub, "iat": iat, "nbf": iat, "exp": iat + ttl,
         "repository": sub.split(":")[1], "ref": "refs/heads/main", "event_name": "push", "jti": hashlib.sha1(sub.encode() + str(iat).encode()).hexdigest()[:12]}
    c.update(extra)
    return c


def sign(header, payload, key="k1"):
    h = b64u(json.dumps(header, separators=(",", ":")).encode())
    p = b64u(json.dumps(payload, separators=(",", ":")).encode())
    msg = f"{h}.{p}".encode()
    sig = run("openssl", "dgst", "-sha256", "-sign", f"/tmp/{key}.pem", data=msg)
    return f"{h}.{p}.{b64u(sig)}"


def token(case):
    rs = lambda kid="k1": {"alg": "RS256", "typ": "JWT", "kid": kid}
    if case == "main":
        return sign(rs(), claims())
    if case == "env_prod":
        return sign(rs(), claims(sub="repo:komorebi/shop:environment:prod", environment="prod"))
    if case == "feature":
        return sign(rs(), claims(sub="repo:komorebi/shop:ref:refs/heads/feature/x", ref="refs/heads/feature/x"))
    if case == "other_repo":
        return sign(rs(), claims(sub="repo:attacker/shop:ref:refs/heads/main"))
    if case == "expired":
        return sign(rs(), claims(iat=NOW - 3600))
    if case == "leeway":
        return sign(rs(), claims(iat=NOW - 930))  # 30 秒前に期限切れ
    if case == "not_yet":
        return sign(rs(), claims(iat=NOW + 600))
    if case == "wrong_aud":
        return sign(rs(), claims(aud="https://github.com/komorebi"))
    if case == "fake_iss":
        c = claims()
        c["iss"] = "https://token.actions.githubusercontent.com.evil.example"
        return sign(rs(), c)
    if case == "rotated_k2":
        return sign(rs("k2"), claims(), key="k2")
    if case == "unknown_key":
        return sign(rs("k1"), claims(), key="evil")  # 自分の鍵で署名し、kid だけ k1 と名乗る
    if case == "tampered":
        t = sign(rs(), claims(sub="repo:komorebi/shop:ref:refs/heads/feature/x"))
        h, _, s = t.split(".")
        p = b64u(json.dumps(claims(sub="repo:komorebi/shop:environment:prod", environment="prod"), separators=(",", ":")).encode())
        return f"{h}.{p}.{s}"  # 中身だけ書きかえる
    if case == "alg_none":
        return f"{b64u(json.dumps({'alg': 'none', 'typ': 'JWT'}).encode())}.{b64u(json.dumps(claims(sub='repo:komorebi/shop:environment:prod')).encode())}."
    if case == "hs256_confusion":
        h = b64u(json.dumps({"alg": "HS256", "typ": "JWT", "kid": "k1"}, separators=(",", ":")).encode())
        p = b64u(json.dumps(claims(sub="repo:komorebi/shop:environment:prod"), separators=(",", ":")).encode())
        mac = hmac.new(KEYS["k1"]["pem"].encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()  # 公開鍵を HMAC の鍵に使う
        return f"{h}.{p}.{b64u(mac)}"
    raise KeyError(case)


class H(BaseHTTPRequestHandler):
    def reply(self, obj, ctype="application/json"):
        body = (json.dumps(obj) if ctype == "application/json" else obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/.well-known/openid-configuration":
            return self.reply({"issuer": ISS, "jwks_uri": f"{ISS}/.well-known/jwks", "id_token_signing_alg_values_supported": ["RS256"]})
        if u.path == "/jwks":
            ks = [{"kty": "RSA", "alg": "RS256", "use": "sig", "kid": k, "e": "AQAB",
                   "n": b64u(v["n"].to_bytes((v["n"].bit_length() + 7) // 8, "big"))} for k, v in KEYS.items() if k != "evil"]
            return self.reply({"keys": ks})
        if u.path.startswith("/pem/"):
            return self.reply(KEYS[u.path[5:]]["pem"], "text/plain")
        if u.path == "/token":
            return self.reply({"value": token(parse_qs(u.query)["case"][0])})
        self.send_error(404)

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
