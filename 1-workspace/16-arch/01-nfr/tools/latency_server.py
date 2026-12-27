"""練習用の API サーバー（127.0.0.1 だけ）。ふつうは 5〜15 ミリ秒で答え、100 回に 1 回ほど 200 ミリ秒かかる。

    python 16-arch/01-nfr/tools/latency_server.py   （Ctrl+C で止める）
"""

import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8766
SLOW_RATE, SLOW_SEC = 0.01, 0.200


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        delay = SLOW_SEC if random.random() < SLOW_RATE else random.uniform(0.005, 0.015)
        time.sleep(delay)
        body = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer.request_queue_size = 128   # 同時に来る接続を待たせる列（ふつうは 5）
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(f"http://127.0.0.1:{PORT}/ で待っています（Ctrl+C で止める）")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
