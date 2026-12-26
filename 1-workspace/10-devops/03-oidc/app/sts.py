"""10-03 の実験の「トークンを受け取る側」（クラウドの STS のかわり。教材用）。

POST /exchange にトークンを送ると、署名を openssl で確かめ（自分では計算しない）、結果を返す。
署名の確かめには、発行者から取った公開鍵（PEM）を使う。alg が RS256 でなければ、確かめずに断る。
"""

import base64
import json
import subprocess
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

IDP = "http://uitho-oidc-idp:8000"
PEMS = {}


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def pem(kid):
    if kid not in PEMS:
        PEMS[kid] = urllib.request.urlopen(f"{IDP}/pem/{kid}").read()
        open(f"/tmp/{kid}.pub", "wb").write(PEMS[kid])
    return f"/tmp/{kid}.pub"


def check(tok):
    h, p, s = tok.split(".")
    header = json.loads(b64d(h))
    if header.get("alg") != "RS256":
        return {"signature": "not-checked", "header": header}
    open("/tmp/sig", "wb").write(b64d(s))
    r = subprocess.run(["openssl", "dgst", "-sha256", "-verify", pem(header["kid"]), "-signature", "/tmp/sig"],
                       input=f"{h}.{p}".encode(), capture_output=True)
    return {"signature": "ok" if r.returncode == 0 else "bad", "header": header, "openssl": r.stdout.decode().strip()}


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        tok = self.rfile.read(int(self.headers["Content-Length"])).decode()
        body = json.dumps(check(tok)).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
