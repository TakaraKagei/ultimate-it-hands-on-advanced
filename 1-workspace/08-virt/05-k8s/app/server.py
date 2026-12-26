"""こもれびの注文の API（教材用）。

    GET /work?ms=20   CPU を ms ミリ秒くらい使ってから答える（アクセスの山を作るため）
    GET /config       環境変数の GREETING と、ファイル /config/greeting の中身を返す
    GET /healthz      動いているか
"""

import json
import os
import socket
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse


class H(BaseHTTPRequestHandler):
    def _send(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/healthz":
            return self._send(200, {"ok": True})
        if u.path == "/work":
            ms = float(parse_qs(u.query).get("ms", ["20"])[0])
            end = time.perf_counter() + ms / 1000
            x = 0
            while time.perf_counter() < end:
                x += 1
            return self._send(200, {"pod": socket.gethostname(), "loops": x})
        if u.path == "/config":
            try:
                f = open("/config/greeting", encoding="utf-8").read().strip()
            except OSError:
                f = None
            return self._send(200, {"pod": socket.gethostname(), "env": os.environ.get("GREETING"), "file": f,
                                    "version": os.environ.get("APP_VERSION")})
        self._send(404, {"error": "not found"})

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
