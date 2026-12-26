"""本店のサーバー（練習用）。メニューと画像と、会員の情報を返す。遠い場所にあるつもりで、毎回少し待つ。

    python3 tools/origin.py 9000 policies/none.json [--delay 100] [--period 10]

  GET /menu.json          今日のメニュー。period 秒ごとに版が上がる（中身に version と published）
  GET /img/<名前>.jpg      画像（60 KB）。/img/<名前>.<版>.jpg でも同じ画像を返す
  GET /api/me             会員の情報（X-User ヘッダーの人の名前とポイント）
  GET /meta               始めた時刻と period（キャッシュしない。店のまねが使う）
  GET /stats              ここまでに来たリクエストの数とバイト数

返すヘッダー：Date・ETag・Last-Modified（30日前）と、ポリシーの JSON で決めた Cache-Control
（パスの先頭が一致する、いちばん長いものを使う）。If-None-Match が ETag と同じなら 304。
"""

import hashlib
import json
import sys
import threading
import time
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

T0 = time.time()
CFG = {"delay": 0.1, "period": 10, "policy": {}}
STATS = {"requests": 0, "bytes": 0, "304": 0}
LOCK = threading.Lock()
IMG = bytes(range(256)) * 240   # 60 KB


def policy_for(path):
    best = ""
    for prefix in CFG["policy"]:
        if path.startswith(prefix) and len(prefix) > len(best):
            best = prefix
    return CFG["policy"].get(best)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/meta", "/stats"):
            body = json.dumps({"t0": T0, "period": CFG["period"]} if path == "/meta" else STATS).encode()
            return self.send(200, {"Content-Type": "application/json", "Cache-Control": "no-store"}, body)
        time.sleep(CFG["delay"])
        if path == "/menu.json":
            v = int((time.time() - T0) // CFG["period"])
            body = json.dumps({"version": v, "published": T0 + v * CFG["period"], "items": ["x" * 40] * 50}).encode()
            ctype = "application/json"
        elif path.startswith("/img/") and path.endswith(".jpg"):
            body, ctype = IMG, "image/jpeg"
        elif path == "/api/me":
            user = self.headers.get("X-User", "guest")
            body = json.dumps({"user": user, "points": sum(map(ord, user)) % 1000}).encode()
            ctype = "application/json"
        else:
            return self.send(404, {"Content-Type": "text/plain"}, b"not found")
        etag = '"' + hashlib.sha256(body).hexdigest()[:16] + '"'
        hd = {"Content-Type": ctype, "ETag": etag, "Date": formatdate(usegmt=True),
              "Last-Modified": formatdate(T0 - 30 * 86400, usegmt=True)}
        cc = policy_for(path)
        if cc:
            hd["Cache-Control"] = cc
        if path == "/api/me":
            hd.pop("Last-Modified")
        inm = self.headers.get("If-None-Match")
        if inm and inm.replace("W/", "") == etag:
            with LOCK:
                STATS["304"] += 1
            return self.send(304, {k: v for k, v in hd.items() if k != "Content-Type"}, b"")
        self.send(200, hd, body)

    def send(self, status, hd, body):
        with LOCK:
            STATS["requests"] += 1 if status != 404 or True else 0
            STATS["bytes"] += len(body)
        self.send_response(status)
        for k, v in hd.items():
            self.send_header(k, v)
        if status != 304:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if status != 304:
            self.wfile.write(body)

    def log_message(self, *a):
        pass


def main(port, policy, *opts):
    o = list(opts)
    CFG["policy"] = json.load(open(policy, encoding="utf-8"))["cache_control"]
    if "--delay" in o:
        CFG["delay"] = float(o[o.index("--delay") + 1]) / 1000
    if "--period" in o:
        CFG["period"] = float(o[o.index("--period") + 1])
    print(f"本店 :{port}（{policy}、待ち {CFG['delay'] * 1000:.0f} ミリ秒）", flush=True)
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
