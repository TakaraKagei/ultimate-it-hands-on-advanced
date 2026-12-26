"""Pod の中身のつもりの小さなサーバー。版（VERSION）とホスト名を返す。SIGTERM を受けたらすぐ終わる。"""

import os
import signal
import socket
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
time.sleep(float(os.environ.get("START_DELAY", "0")))   # 起動に時間のかかるアプリのまね


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = f'{{"version": "{os.environ.get("VERSION", "?")}", "host": "{socket.gethostname()}"}}'.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
