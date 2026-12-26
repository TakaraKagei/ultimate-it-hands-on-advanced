"""後輩の山田さんが書いたロードバランサ（A01-NET-005-R1 で調べる対象）。

山田さんの報告：「振り分け先がときどき遅くなるので、0.3秒で返事がなければ、次の振り分け先で
やり直すようにしました（3回まで）。お客さまにエラーが見えなくなりました」

    python3 review/yamada_lb.py 8000 9001,9002,9003
"""

import http.client
import itertools
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BACKENDS = []
NEXT = None
LOCK = threading.Lock()


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def handle_any(self, method):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n) if n else None
        for _ in range(3):                                   # 3回までやり直す
            with LOCK:
                b = next(NEXT)
            try:
                c = http.client.HTTPConnection("127.0.0.1", int(b), timeout=0.3)
                c.request(method, self.path, body=body, headers={"Content-Type": "application/json"})
                r = c.getresponse()
                data = r.read()
                c.close()
            except OSError:
                continue                                     # 遅い・つながらない → 次へ
            self.send_response(r.status)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Backend", b)
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(502)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self.handle_any("GET")

    def do_POST(self):
        self.handle_any("POST")

    def log_message(self, *a):
        pass


def main(port, backends):
    global BACKENDS, NEXT
    BACKENDS = backends.split(",")
    NEXT = itertools.cycle(BACKENDS)
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer.request_queue_size = 256
    print(f"山田さんのロードバランサ :{port} → {backends}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
