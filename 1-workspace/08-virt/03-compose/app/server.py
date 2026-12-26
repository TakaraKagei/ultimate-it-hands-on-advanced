"""予約APIのつもりの小さなサーバー。自分のホスト名を返す。SIGTERM を受けたらすぐ終わる。"""

import os
import signal
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = f'{{"host": "{socket.gethostname()}", "mode": "{os.environ.get("APP_MODE", "?")}"}}'.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
