"""練習用のメニュー API（12-03）。127.0.0.1 だけで動く。

    python app/menu_api.py <名前> <ポート> <遅さの型 normal|pause>

自分で測った時間を、Prometheus の書き方の /metrics で見せる。
- ヒストグラム（区切りは BUCKETS。0.3 秒の区切りはない）
- サマリー（自分の記録だけで計算した p50・p90・p99）
pause の型は、ときどき止まる（ごみ集めで止まるような）遅さがある。
"""

import math
import random
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAME, PORT, KIND = sys.argv[1], int(sys.argv[2]), sys.argv[3]
BUCKETS = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5]
RNG = random.Random(PORT)
LOCK = threading.Lock()
SEEN = []          # サマリーのために、全部の時間を持っておく（本物はもっと工夫する）
COUNTS = [0] * (len(BUCKETS) + 1)
TOTAL = [0.0]


def delay():
    d = RNG.lognormvariate(math.log(0.035), 0.45)
    if KIND == "pause" and RNG.random() < 0.06:
        d += RNG.uniform(0.28, 0.70)
    return d


def observe(sec):
    with LOCK:
        SEEN.append(sec)
        TOTAL[0] += sec
        for i, b in enumerate(BUCKETS):
            if sec <= b:
                COUNTS[i] += 1
                break
        else:
            COUNTS[-1] += 1


def metrics():
    with LOCK:
        s = sorted(SEEN)
        lines = ["# HELP menu_request_seconds 処理の時間", "# TYPE menu_request_seconds histogram"]
        cum = 0
        for b, c in zip(BUCKETS + [math.inf], COUNTS):
            cum += c
            le = "+Inf" if b == math.inf else repr(b)
            lines.append(f'menu_request_seconds_bucket{{instance="{NAME}",le="{le}"}} {cum}')
        lines.append(f'menu_request_seconds_sum{{instance="{NAME}"}} {TOTAL[0]:.6f}')
        lines.append(f'menu_request_seconds_count{{instance="{NAME}"}} {len(s)}')
        lines += ["# HELP menu_request_summary_seconds 処理の時間（このサーバーだけの分位点）", "# TYPE menu_request_summary_seconds summary"]
        for q in (0.5, 0.9, 0.99):
            v = s[max(0, math.ceil(q * len(s)) - 1)] if s else float("nan")
            lines.append(f'menu_request_summary_seconds{{instance="{NAME}",quantile="{q}"}} {v:.6f}')
        lines.append(f'menu_request_summary_seconds_sum{{instance="{NAME}"}} {TOTAL[0]:.6f}')
        lines.append(f'menu_request_summary_seconds_count{{instance="{NAME}"}} {len(s)}')
    return "\n".join(lines) + "\n"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/metrics":
            body = metrics().encode()
        else:
            t = time.perf_counter()
            time.sleep(delay())
            observe(time.perf_counter() - t)
            body = b'{"menu": "ok"}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
