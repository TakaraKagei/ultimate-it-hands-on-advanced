"""練習用のログインのサービス（認可サーバー・OpenID プロバイダー）。

    python3 tools/idp.py 9000 [--no-pkce] [--loose-redirect] [--access-ttl 300] [--no-rotation]

  起動のたびに、RSA の鍵（2048ビット）をメモリの中だけで作る（ファイルには書かない）。
  ログインの画面は省き、/authorize の user= で「誰がログインしたか」を決める。

  GET  /.well-known/openid-configuration   どこに何があるか
  GET  /jwks                               署名を確かめる公開鍵（JWK）
  GET  /authorize?...&user=alice           302 で redirect_uri?code=...&state=... に戻す
  POST /token                              code → アクセストークン・ID トークン・リフレッシュトークン
                                           refresh_token → 新しいトークン（古いリフレッシュトークンは使えなくなる）
  POST /revoke                             トークンを取り消す（RFC 7009。わからないトークンでも200）
  GET  /userinfo                           Authorization: Bearer <アクセストークン> で、その人の情報
  GET  /log                                ここまでの出来事（何を受け付け、何を断ったか）

登録してあるアプリ：shop-app（戻り先 http://127.0.0.1:8001/callback）、other-app（http://127.0.0.1:8002/cb）
"""

import base64
import hashlib
import json
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

PORT = 9000
ISS = None
CLIENTS = {"shop-app": "http://127.0.0.1:8001/callback", "other-app": "http://127.0.0.1:8002/cb"}
USERS = {"alice": "Alice", "bob": "Bob", "mallory": "Mallory"}
CFG = {"pkce": True, "loose": False, "access_ttl": 300, "rotation": True}
LOCK = threading.Lock()
CODES, ACCESS, REFRESH, FAMILIES, LOG = {}, {}, {}, {}, []
KEY = {}


# ---------------------------------------------------------------- RSA（練習用。標準ライブラリだけ）
def _probable_prime(bits):
    small = [p for p in range(3, 2000, 2) if all(p % q for q in range(3, int(p ** 0.5) + 1, 2))]
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if any(c % p == 0 for p in small):
            continue
        d, r = c - 1, 0
        while d % 2 == 0:
            d //= 2
            r += 1
        for _ in range(40):
            a = secrets.randbelow(c - 3) + 2
            x = pow(a, d, c)
            if x in (1, c - 1):
                continue
            for _ in range(r - 1):
                x = pow(x, 2, c)
                if x == c - 1:
                    break
            else:
                break
        else:
            return c


def make_key(bits=2048):
    e = 65537
    while True:
        p, q = _probable_prime(bits // 2), _probable_prime(bits // 2)
        phi = (p - 1) * (q - 1)
        if p != q and phi % e:
            n = p * q
            return {"n": n, "e": e, "d": pow(e, -1, phi), "kid": "k-" + secrets.token_hex(4)}


def b64url(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def sign_jwt(claims):
    header = {"alg": "RS256", "typ": "JWT", "kid": KEY["kid"]}
    si = (b64url(json.dumps(header, separators=(",", ":")).encode()) + "." +
          b64url(json.dumps(claims, separators=(",", ":")).encode())).encode()
    k = (KEY["n"].bit_length() + 7) // 8
    t = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(si).digest()
    em = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    sig = pow(int.from_bytes(em, "big"), KEY["d"], KEY["n"]).to_bytes(k, "big")
    return si.decode() + "." + b64url(sig)


def jwks():
    n = KEY["n"]
    return {"keys": [{"kty": "RSA", "alg": "RS256", "use": "sig", "kid": KEY["kid"],
                      "n": b64url(n.to_bytes((n.bit_length() + 7) // 8, "big")), "e": b64url(KEY["e"].to_bytes(3, "big"))}]}


# ---------------------------------------------------------------- 出来事の記録
def log(event, **kw):
    with LOCK:
        LOG.append({"t": round(time.time(), 3), "event": event, **kw})


def issue(client_id, user, scope, nonce, family=None):
    now = int(time.time())
    at, rt = secrets.token_urlsafe(24), secrets.token_urlsafe(32)
    family = family or secrets.token_hex(6)
    with LOCK:
        ACCESS[at] = {"user": user, "client": client_id, "exp": now + CFG["access_ttl"], "family": family}
        REFRESH[rt] = {"user": user, "client": client_id, "scope": scope, "family": family, "used": False}
        FAMILIES.setdefault(family, {"revoked": False})
    out = {"access_token": at, "token_type": "Bearer", "expires_in": CFG["access_ttl"], "refresh_token": rt,
           "scope": scope}
    if "openid" in scope.split():
        out["id_token"] = sign_jwt({"iss": ISS, "sub": user, "aud": client_id, "iat": now, "exp": now + 600,
                                    "nonce": nonce, "name": USERS[user]})
    return out


def revoke_family(family, why):
    with LOCK:
        FAMILIES[family]["revoked"] = True
        for d in (ACCESS, REFRESH):
            for k in [k for k, v in d.items() if v["family"] == family]:
                del d[k]
    log("family_revoked", family=family, why=why)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/.well-known/openid-configuration":
            return self.json(200, {"issuer": ISS, "authorization_endpoint": ISS + "/authorize",
                                   "token_endpoint": ISS + "/token", "jwks_uri": ISS + "/jwks",
                                   "userinfo_endpoint": ISS + "/userinfo", "revocation_endpoint": ISS + "/revoke",
                                   "code_challenge_methods_supported": ["S256"],
                                   "id_token_signing_alg_values_supported": ["RS256"]})
        if u.path == "/jwks":
            return self.json(200, jwks())
        if u.path == "/log":
            with LOCK:
                return self.json(200, LOG)
        if u.path == "/userinfo":
            at = self.headers.get("Authorization", "").removeprefix("Bearer ")
            with LOCK:
                a = ACCESS.get(at)
            if not a or a["exp"] <= time.time():
                log("userinfo_rejected")
                return self.json(401, {"error": "invalid_token"})
            return self.json(200, {"sub": a["user"], "name": USERS[a["user"]], "client": a["client"]})
        if u.path == "/authorize":
            return self.authorize(q)
        self.json(404, {"error": "not_found"})

    def authorize(self, q):
        cid, ru = q.get("client_id"), q.get("redirect_uri", "")
        registered = CLIENTS.get(cid)
        ok_ru = registered is not None and (ru.startswith(registered.rsplit("/", 1)[0]) if CFG["loose"] else ru == registered)
        if not ok_ru:
            log("authorize_rejected", why="redirect_uri", redirect_uri=ru)
            return self.json(400, {"error": "invalid_request", "error_description": "redirect_uri が登録と違う"})
        back = {"state": q["state"]} if "state" in q else {}
        if q.get("response_type") != "code":
            return self.redirect(ru, {"error": "unsupported_response_type", **back})
        if CFG["pkce"] and (not q.get("code_challenge") or q.get("code_challenge_method") != "S256"):
            return self.redirect(ru, {"error": "invalid_request", "error_description": "PKCE（S256）が必要", **back})
        user = q.get("user")
        if user not in USERS:
            return self.redirect(ru, {"error": "access_denied", **back})
        code = secrets.token_urlsafe(24)
        with LOCK:
            CODES[code] = {"client": cid, "redirect_uri": ru, "user": user, "scope": q.get("scope", ""),
                           "nonce": q.get("nonce"), "challenge": q.get("code_challenge"), "exp": time.time() + 60}
        log("code_issued", user=user, client=cid)
        self.redirect(ru, {"code": code, **back})

    def do_POST(self):
        u = urlparse(self.path)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        f = {k: v[0] for k, v in parse_qs(body).items()}
        if u.path == "/revoke":
            tok = f.get("token", "")
            with LOCK:
                r = REFRESH.get(tok) or ACCESS.get(tok)
            if r:
                revoke_family(r["family"], "revoke")
            return self.json(200, {})
        if u.path != "/token":
            return self.json(404, {"error": "not_found"})
        if f.get("grant_type") == "authorization_code":
            with LOCK:
                c = CODES.pop(f.get("code", ""), None)
            if not c or c["exp"] < time.time() or c["client"] != f.get("client_id") or c["redirect_uri"] != f.get("redirect_uri"):
                log("token_rejected", why="code")
                return self.json(400, {"error": "invalid_grant"})
            if c["challenge"] or CFG["pkce"]:
                v = f.get("code_verifier", "")
                calc = b64url(hashlib.sha256(v.encode()).digest())
                if not v or calc != c["challenge"]:
                    log("token_rejected", why="pkce")
                    return self.json(400, {"error": "invalid_grant", "error_description": "code_verifier が合わない"})
            log("token_issued", user=c["user"], client=c["client"])
            return self.json(200, issue(c["client"], c["user"], c["scope"], c["nonce"]))
        if f.get("grant_type") == "refresh_token":
            rt = f.get("refresh_token", "")
            with LOCK:
                r = REFRESH.get(rt)
            if not r or r["client"] != f.get("client_id"):
                log("refresh_rejected", why="unknown")
                return self.json(400, {"error": "invalid_grant"})
            if r["used"]:
                revoke_family(r["family"], "reuse")
                return self.json(400, {"error": "invalid_grant", "error_description": "使用済みのリフレッシュトークン"})
            if CFG["rotation"]:
                with LOCK:
                    r["used"] = True
                log("refresh_rotated", user=r["user"])
                return self.json(200, issue(r["client"], r["user"], r["scope"], None, family=r["family"]))
            out = issue(r["client"], r["user"], r["scope"], None, family=r["family"])
            with LOCK:
                del REFRESH[out["refresh_token"]]
            out["refresh_token"] = rt
            log("refresh_same", user=r["user"])
            return self.json(200, out)
        self.json(400, {"error": "unsupported_grant_type"})

    def redirect(self, ru, params):
        sep = "&" if "?" in ru else "?"
        self.send_response(302)
        self.send_header("Location", ru + sep + urlencode(params))
        self.send_header("Content-Length", "0")
        self.end_headers()

    def json(self, status, d):
        b = json.dumps(d, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


def main(port="9000", *opts):
    global ISS
    o = list(opts)
    CFG["pkce"] = "--no-pkce" not in o
    CFG["loose"] = "--loose-redirect" in o
    CFG["rotation"] = "--no-rotation" not in o
    if "--access-ttl" in o:
        CFG["access_ttl"] = int(o[o.index("--access-ttl") + 1])
    ISS = f"http://127.0.0.1:{port}"
    t0 = time.time()
    KEY.update(make_key())
    print(f"ログインのサービス {ISS}（鍵 {KEY['kid']} を {time.time() - t0:.1f} 秒で作った、"
          f"PKCE {'必須' if CFG['pkce'] else 'なし'}）", flush=True)
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
