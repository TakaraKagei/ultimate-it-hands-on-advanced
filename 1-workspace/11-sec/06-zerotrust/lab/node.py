"""11-06 の練習用のノード（コンテナの中で動く。標準ライブラリだけ）。

    python node.py service <名前> <flat|zt>   # 社内のサービス（wiki・payroll・db）
    python node.py proxy                      # ゼロトラストの入口（毎回、人・端末・決まりを確かめる）
    python node.py probe '<JSON>'             # 端末から試す（結果を JSON で出す）
"""

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = "/state"
DATA = {"wiki": {"title": "社内 wiki", "secret_level": "社内"},
        "payroll": {"title": "給料の一覧", "rows": [["suzuki", 410000], ["tanaka", 380000]]},
        "db": {"title": "会員 DB", "members": 12000}}
POLICY = {"wiki": {"groups": ["eng", "hr"]}, "payroll": {"groups": ["hr"]}}   # db は入口から出さない
MIN_OS = 15


def key(name):
    with open(f"{STATE}/{name}.key", "rb") as f:
        return f.read()


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def verify_token(tok, now):
    try:
        body, sig = tok.split(".")
    except ValueError:
        return None, "token_malformed"
    if not hmac.compare_digest(sig, hmac.new(key("idp"), body.encode(), hashlib.sha256).hexdigest()):
        return None, "token_bad_signature"
    claims = json.loads(b64d(body))
    if now >= claims["exp"]:
        return None, "token_expired"
    return claims, "ok"


def log(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


class Base(BaseHTTPRequestHandler):
    def reply(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def service(name, mode):
    trust = ipaddress.ip_network(os.environ.get("TRUST_CIDR", "10.231.1.0/24"))

    class H(Base):
        def do_GET(self):
            src = ipaddress.ip_address(self.client_address[0])
            if mode == "flat":
                if src in trust:
                    return self.reply(200, {"service": name, "data": DATA[name], "why": "社内のアドレスなので信じた"})
                return self.reply(403, {"error": "社外"})
            user, ts, sig = (self.headers.get(h, "") for h in ("X-ZT-User", "X-ZT-Time", "X-ZT-Assertion"))
            msg = f"{user}|{name}|{ts}".encode()
            if sig and ts.isdigit() and abs(time.time() - int(ts)) <= 30 and \
                    hmac.compare_digest(sig, hmac.new(key("proxy"), msg, hashlib.sha256).hexdigest()):
                return self.reply(200, {"service": name, "data": DATA[name], "why": f"入口が確かめた {user}"})
            return self.reply(403, {"error": "入口を通っていない"})

    ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()


def proxy():
    class H(Base):
        def decide(self):
            now = time.time()
            parts = self.path.strip("/").split("/")
            res = parts[0]
            tok = (self.headers.get("Authorization") or "").removeprefix("Bearer ")
            if not tok:
                return res, None, None, 401, "no_token"
            claims, why = verify_token(tok, now)
            if not claims:
                return res, None, None, 401, why
            dev, ts, proof = (self.headers.get(h, "") for h in ("X-Device", "X-Device-Time", "X-Device-Proof"))
            if dev != claims["device"]:
                return res, claims["sub"], dev, 403, "device_mismatch"
            with open(f"{STATE}/devices.json") as f:
                devices = json.load(f)
            d = devices.get(dev)
            if not d:
                return res, claims["sub"], dev, 403, "unknown_device"
            msg = f"GET {self.path} {ts}".encode()
            good = hmac.new(bytes.fromhex(d["key"]), msg, hashlib.sha256).hexdigest()
            if not (ts.isdigit() and abs(now - int(ts)) <= 30 and hmac.compare_digest(proof, good)):
                return res, claims["sub"], dev, 403, "bad_device_proof"
            if d["os"] < MIN_OS or not d["disk_encrypted"]:
                return res, claims["sub"], dev, 403, "device_posture"
            pol = POLICY.get(res)
            if not pol:
                return res, claims["sub"], dev, 403, "no_policy"
            if not set(claims["groups"]) & set(pol["groups"]):
                return res, claims["sub"], dev, 403, "group"
            return res, claims["sub"], dev, 200, "ok"

        def do_GET(self):
            res, user, dev, code, why = self.decide()
            log({"time": round(time.time(), 2), "user": user, "device": dev, "resource": res, "status": code, "reason": why})
            if code != 200:
                return self.reply(code, {"error": why})
            ts = str(int(time.time()))
            sig = hmac.new(key("proxy"), f"{user}|{res}|{ts}".encode(), hashlib.sha256).hexdigest()
            req = urllib.request.Request(f"http://{res}:8080/", headers={"X-ZT-User": user, "X-ZT-Time": ts, "X-ZT-Assertion": sig})
            try:
                with urllib.request.urlopen(req, timeout=3) as r:
                    return self.reply(r.status, json.loads(r.read()))
            except urllib.error.HTTPError as e:
                return self.reply(e.code, json.loads(e.read()))

    ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()


def probe(spec):
    """{"scan": [ホスト...]} か {"get": URL, "token":..., "device":..., "device_key":...}"""
    s = json.loads(spec)
    if "scan" in s:
        out = {}
        for h in s["scan"]:
            try:
                with socket.create_connection((h, 8080), timeout=1):
                    out[h] = "open"
            except socket.gaierror:
                out[h] = "no_name"
            except OSError as e:
                out[h] = type(e).__name__
        return out
    headers = {}
    if s.get("token"):
        headers["Authorization"] = "Bearer " + s["token"]
    if s.get("device"):
        ts = str(int(time.time()))
        path = "/" + s["get"].split("/", 3)[3]
        headers.update({"X-Device": s["device"], "X-Device-Time": ts,
                        "X-Device-Proof": hmac.new(bytes.fromhex(s["device_key"]), f"GET {path} {ts}".encode(), hashlib.sha256).hexdigest()})
    try:
        with urllib.request.urlopen(urllib.request.Request(s["get"], headers=headers), timeout=3) as r:
            return {"status": r.status, "body": json.loads(r.read())}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": json.loads(e.read())}
    except OSError as e:
        return {"status": 0, "body": {"error": type(e).__name__ + ": " + str(e)[:60]}}


if __name__ == "__main__":
    role = sys.argv[1]
    if role == "service":
        service(sys.argv[2], sys.argv[3])
    elif role == "proxy":
        proxy()
    else:
        print(json.dumps(probe(sys.argv[2]), ensure_ascii=False))
