"""CDN の入口（エッジ）のまね。あなたの edgecache.Edge を使って、本店の前に立つ。

    python3 tools/edge.py 8000 9000

返事に X-Cache（HIT・MISS など）と Age を付ける。GET /_purge?path=/menu.json で、そのパスを消す。
GET /_stats で、結果ごとの数と、本店へのリクエストの数・バイト数を返す。
"""

import json
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import edgecache  # noqa: E402

PASS = ("x-user", "accept-encoding", "accept-language", "authorization", "cache-control",
        "if-none-match", "if-modified-since")


def make_fetch(origin):
    def fetch(path, headers):
        req = urllib.request.Request(f"http://127.0.0.1:{origin}{path}", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, dict(r.headers.items()), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers.items()), e.read() if e.code != 304 else b""
    return fetch


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    edge = None

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/_stats":
            return self.send(200, {"Content-Type": "application/json"}, json.dumps(self.edge.stats).encode())
        if u.path == "/_purge":
            ok = self.edge.purge(parse_qs(u.query).get("path", [""])[0])
            return self.send(200, {"Content-Type": "text/plain"}, b"purged\n" if ok else b"none\n")
        req = {k: v for k, v in self.headers.items() if k.lower() in PASS}
        status, hd, body, _outcome = self.edge.get(u.path, req)
        self.send(status, hd, body)

    def send(self, status, hd, body):
        self.send_response(status)
        for k, v in hd.items():
            if k.lower() not in ("content-length", "transfer-encoding", "connection", "server"):
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def refresher(edge):
    while True:
        time.sleep(0.05)
        edge.refresh()


def main(port, origin):
    H.edge = edgecache.Edge(make_fetch(origin))
    threading.Thread(target=refresher, args=(H.edge,), daemon=True).start()
    print(f"エッジ :{port} → 本店 :{origin}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
