"""練習用の裏のサービス（12-05）。127.0.0.1 だけで動く。

    python lab/backend.py <名前> <ポート>

GET /item  … 品物の情報（約 15ms）
GET /recs  … おすすめ（約 10ms）
GET /_fault?mode=ok|slow|error … わざと壊す（slow は 800ms 遅らせる、error は 500 を返す）
"""

import json
import math
import random
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

NAME, PORT = sys.argv[1], int(sys.argv[2])
MODE = ["ok"]
RNG = random.Random(PORT)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def reply(self, code, obj):
        b = json.dumps(obj).encode()
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            pass                                   # 呼んだ側が、待ちきれずに切った

    def do_GET(self):
        u = urlsplit(self.path)
        if u.path == "/_fault":
            MODE[0] = parse_qs(u.query).get("mode", ["ok"])[0]
            return self.reply(200, {"mode": MODE[0]})
        base = 0.010 if u.path == "/recs" else 0.015
        time.sleep(RNG.lognormvariate(math.log(base), 0.3) + (0.8 if MODE[0] == "slow" else 0))
        if MODE[0] == "error":
            return self.reply(500, {"error": "broken", "by": NAME})
        self.reply(200, {"by": NAME, "data": "ok"})


class Server(ThreadingHTTPServer):
    request_queue_size = 512
    daemon_threads = True


Server(("127.0.0.1", PORT), H).serve_forever()
