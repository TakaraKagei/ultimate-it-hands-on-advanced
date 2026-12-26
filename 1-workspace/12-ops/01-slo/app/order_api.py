"""練習用の注文 API（12-01）。127.0.0.1 だけで動く。

    python app/order_api.py 8701 out/server.jsonl

GET /menu・POST /orders・GET /healthz（ロードバランサの見回り）。
仕事をするのは 4 人（同時に 4 つまで）。5 つ目からは、空くまで待つ。サーバーの記録の時間は、仕事を始めてから終わるまで（待った時間は入らない）。
GET /_mode?m=degraded で、注文が使う在庫の仕組みが不調になる（遅く、ときどき失敗する）。
"""

import json
import random
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WORKERS = threading.Semaphore(4)
LOCK = threading.Lock()
RNG = random.Random(2026)
MODE = {"m": "normal"}


def rnd():
    with LOCK:
        return RNG.random(), RNG.lognormvariate(0, 0.35)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body=b"{}"):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def work(self, path):
        if path == "/healthz":
            return 200, 0.001
        r, f = rnd()
        if path == "/menu":
            return (500 if r < 0.001 else 200), 0.015 * f
        if path == "/orders":
            if MODE["m"] == "degraded":
                return (503 if r < 0.08 else 200), 0.17 * f
            return (500 if r < 0.001 else 200), 0.05 * f
        return 404, 0.001

    def handle_req(self):
        path = self.path.split("?")[0]
        if path == "/_mode":
            MODE["m"] = self.path.split("m=")[1]
            return self.reply(200)
        with WORKERS:
            t = time.perf_counter()
            code, sec = self.work(path)
            time.sleep(sec)
            ms = (time.perf_counter() - t) * 1000
        try:
            self.reply(code)
        except (BrokenPipeError, ConnectionResetError):
            code = "client_gone"                    # 利用者がもう待っていない
        with LOCK:
            with open(sys.argv[2], "a", encoding="utf-8") as fp:
                fp.write(json.dumps({"t": round(time.time(), 3), "path": path, "status": code, "server_ms": round(ms, 1)}) + "\n")

    do_GET = do_POST = handle_req


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
