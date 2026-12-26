"""練習用の L7 ロードバランサ（HTTP の中身を見て、1つのリクエストごとに振り分ける）。

    python3 tools/lb.py 8000 9001,9002,9003 [--strategy rr|least|random|p2c] [--no-health]

学習者の balancer.py（A01-NET-005-H1）と health.py（A01-NET-005-H2）を使う。
- 1秒ごとに GET /health で確かめる（rise 2・fall 3）。--no-health なら確かめない
- 実際の返事で、5xx か接続の失敗が5回続いたら、10秒外す
- GET だけは、接続に失敗したら、別の振り分け先で1回だけやり直す（POST はやり直さない）
返事に X-Backend（どの振り分け先か）を付ける。
"""

import http.client
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from balancer import Pool  # noqa: E402
from health import Health  # noqa: E402

POOL = HEALTH = None
USE_HEALTH = True


def refresh(now):
    for b in POOL.backends:
        POOL.set_up(b, HEALTH.is_up(b, now) if USE_HEALTH else True)


def checker():
    while True:
        for b in POOL.backends:
            try:
                c = http.client.HTTPConnection("127.0.0.1", int(b), timeout=0.5)
                c.request("GET", "/health")
                r = c.getresponse()
                r.read()                       # 中身を読んでから閉じる（読まずに閉じると、相手に RST が届く）
                ok = r.status == 200
                c.close()
            except OSError:
                ok = False
            change = HEALTH.check(b, ok, time.monotonic())
            if change:
                print(f"{time.strftime('%H:%M:%S')} {b} {change}", flush=True)
        refresh(time.monotonic())
        time.sleep(1.0)


def forward(method, path, headers, body, b):
    c = http.client.HTTPConnection("127.0.0.1", int(b), timeout=5)
    c.request(method, path, body=body, headers=headers)
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, r.getheader("Content-Type", "application/json"), data


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def handle_any(self, method):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n) if n else None
        headers = {"Content-Type": self.headers.get("Content-Type", "application/json")}
        tries = 2 if method == "GET" else 1
        tried = set()
        for _ in range(tries):
            refresh(time.monotonic())
            b = POOL.pick()
            if b is None or b in tried:
                break
            tried.add(b)
            POOL.acquire(b)
            try:
                status, ctype, data = forward(method, self.path, headers, body, b)
            except OSError:
                HEALTH.observe(b, None, time.monotonic())
                continue
            finally:
                POOL.release(b)
            HEALTH.observe(b, status, time.monotonic())
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Backend", b)
            self.end_headers()
            self.wfile.write(data)
            return
        msg = b'{"error": "no backend"}'
        self.send_response(502)
        self.send_header("Content-Length", str(len(msg)))
        self.end_headers()
        self.wfile.write(msg)

    def do_GET(self):
        self.handle_any("GET")

    def do_POST(self):
        self.handle_any("POST")

    def log_message(self, *a):
        pass


def main(port, backends, *opts):
    global POOL, HEALTH, USE_HEALTH
    o = list(opts)
    strategy = o[o.index("--strategy") + 1] if "--strategy" in o else "rr"
    USE_HEALTH = "--no-health" not in o
    POOL = Pool(backends.split(","), strategy)
    HEALTH = Health(rise=2, fall=3, eject_after=5, eject_s=10.0)
    if USE_HEALTH:
        threading.Thread(target=checker, daemon=True).start()
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer.request_queue_size = 256
    print(f"L7 ロードバランサ :{port} → {backends}（{strategy}・確認 {'あり' if USE_HEALTH else 'なし'}）", flush=True)
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
