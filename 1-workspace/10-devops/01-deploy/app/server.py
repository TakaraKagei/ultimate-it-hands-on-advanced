"""10-01 の実験の注文の API。版・失敗の割合・遅れを環境変数で決める。

VERSION（v1 など）・ERROR_RATE（0〜1）・EXTRA_MS（足す遅れ）
"""

import os
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = os.environ.get("VERSION", "v1")
ERR = float(os.environ.get("ERROR_RATE", "0"))
EXTRA = float(os.environ.get("EXTRA_MS", "0")) / 1000
rnd = random.Random(os.environ.get("SEED", VERSION + os.uname().nodename))


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        time.sleep(0.005 + EXTRA)
        bad = rnd.random() < ERR
        body = (b"error\n" if bad else b"ok\n")
        self.send_response(500 if bad else 200)
        self.send_header("X-Version", VERSION)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
