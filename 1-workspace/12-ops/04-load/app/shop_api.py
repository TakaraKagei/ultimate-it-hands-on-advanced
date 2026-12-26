"""練習用のお店の API（12-04）。127.0.0.1 だけで動く。

    python app/shop_api.py <ポート> <記録の jsonl> <係の数> <待ちの上限 -1=上限なし> [止まる間隔 秒] [止まる長さ 秒]

- 係（ワーカー）が同時に処理できるのは「係の数」まで。1 件の処理は平均 20ms（ばらつきあり）
- 係が空くのを待つ列が「待ちの上限」に達したら、すぐ 503 を返す（負荷を落とす）
- 止まる間隔を指定すると、その間隔ごとに全員が止まる（ごみ集めや、別の処理で詰まるような止まり方）
記録：1 件 1 行 {arrive_ns, start_ns, end_ns, status}
"""

import json
import math
import random
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, LOG, WORKERS, QLIMIT = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
EVERY = float(sys.argv[5]) if len(sys.argv) > 5 else 0
STALL = float(sys.argv[6]) if len(sys.argv) > 6 else 0
SEM = threading.Semaphore(WORKERS)
LOCK = threading.Lock()
WAITING = [0]
RNG = random.Random(PORT)
T0 = time.monotonic()
OUT = open(LOG, "a", encoding="utf-8", buffering=1)   # 1 行ずつ書き出す（止められても消えない）


def service_time():
    with LOCK:
        return RNG.lognormvariate(math.log(0.018), 0.45)   # 平均は約 20ms


def wait_stall():
    if not EVERY:
        return
    phase = (time.monotonic() - T0) % EVERY
    if phase < STALL:
        time.sleep(STALL - phase)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def do_GET(self):
        arrive = time.time_ns()
        with LOCK:
            full = QLIMIT >= 0 and WAITING[0] >= QLIMIT
            if not full:
                WAITING[0] += 1
        if full:
            status, start = 503, arrive
        else:
            SEM.acquire()
            with LOCK:
                WAITING[0] -= 1
            start = time.time_ns()
            try:
                wait_stall()
                time.sleep(service_time())
            finally:
                SEM.release()
            status = 200
        end = time.time_ns()
        body = b"ok" if status == 200 else b"busy"
        try:
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            status = "client_gone"            # 利用者があきらめて切ったあとだった
        with LOCK:
            OUT.write(json.dumps({"arrive_ns": arrive, "start_ns": start, "end_ns": end, "status": status}) + "\n")


class Server(ThreadingHTTPServer):
    request_queue_size = 1024
    daemon_threads = True


try:
    Server(("127.0.0.1", PORT), H).serve_forever()
finally:
    OUT.close()
