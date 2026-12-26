"""本店のメニューの API（練習用）。GET /menu?size=N に N バイトのメニューを返し、1行の JSON でログを書く。

    ip netns exec hq python3 tools/menu_server.py 8080 out/server.log

ログ：{"ts", "req"（X-Request-Id）, "store"（X-Store）, "path", "status", "bytes", "ms"}
ms は、返事を書き終えるまでの時間（相手が受け取ったかどうかは、わからない）。
"""

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

LOG = None


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        t0 = time.monotonic()
        u = urlparse(self.path)
        size = int(parse_qs(u.query).get("size", ["800"])[0])
        body = (b'{"items":[' + b'"x",' * (size // 4))[:size - 2] + b"]}"
        status = 200
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
        except OSError:
            status = 499
        rec = {"ts": round(time.time(), 3), "req": self.headers.get("X-Request-Id", "-"),
               "store": self.headers.get("X-Store", "-"), "path": u.path, "status": status,
               "bytes": len(body), "ms": round((time.monotonic() - t0) * 1000, 1)}
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    LOG = sys.argv[2]
    ThreadingHTTPServer(("0.0.0.0", int(sys.argv[1])), H).serve_forever()
