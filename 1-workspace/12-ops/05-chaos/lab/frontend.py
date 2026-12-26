"""練習用のフロント（12-05）。127.0.0.1 だけで動く。

    python lab/frontend.py <ポート> <naive|resilient> <記録の jsonl>

GET /page … 品物（3 台の item のどれか）と、おすすめ（recs）を呼んで、ページを返す。
naive    ：タイムアウト 5 秒、再試行なし、3 台に順番に送る。おすすめが失敗したらページも失敗（502）
resilient：品物はタイムアウト 250ms、失敗したら別の台に 1 回だけ再試行。台ごとにサーキットブレーカー。
           おすすめはタイムアウト 100ms。失敗したら、おすすめなしのページを返す（degraded）
"""

import itertools
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from breaker import Breaker  # noqa: E402

PORT, MODE, LOG = int(sys.argv[1]), sys.argv[2], sys.argv[3]
ITEMS = {"a": 8741, "b": 8742, "c": 8743}
RECS = 8744
RR = itertools.cycle(list(ITEMS))
RR_LOCK, OUT_LOCK = threading.Lock(), threading.Lock()
BREAKERS = {n: Breaker() for n in ITEMS}
OUT = open(LOG, "a", encoding="utf-8", buffering=1)


def call(port, path, timeout):
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=timeout) as r:
            r.read()
            res = "ok"
    except urllib.error.HTTPError as e:
        res = f"http_{e.code}"
    except TimeoutError:
        res = "timeout"
    except urllib.error.URLError as e:
        res = "timeout" if isinstance(e.reason, TimeoutError) else "refused"
    except OSError:
        res = "refused"
    return res, round((time.perf_counter() - t) * 1000, 1)


def next_items():
    with RR_LOCK:
        first = next(RR)
    order = list(ITEMS)
    i = order.index(first)
    return order[i:] + order[:i]


def get_item(tries):
    if MODE == "naive":
        name = next_items()[0]
        res, ms = call(ITEMS[name], "/item", 5)
        tries.append({"to": name, "res": res, "ms": ms})
        return res == "ok"
    attempts = 0
    for name in next_items():
        if attempts == 2:
            break
        if not BREAKERS[name].allow():
            tries.append({"to": name, "res": "skipped", "state": "open"})
            continue
        state = BREAKERS[name].state            # 通したときの状態（half_open なら、試しの 1 件）
        res, ms = call(ITEMS[name], "/item", 0.25)
        BREAKERS[name].record(res == "ok")
        tries.append({"to": name, "res": res, "ms": ms, "state": state})
        attempts += 1
        if res == "ok":
            return True
    return False


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def do_GET(self):
        t0 = time.time_ns()
        tries = []
        ok_item = get_item(tries)
        rec_res, rec_ms = call(RECS, "/recs", 5 if MODE == "naive" else 0.1)
        degraded = False
        if not ok_item:
            code = 502
        elif rec_res != "ok":
            code, degraded = (502, False) if MODE == "naive" else (200, True)
        else:
            code = 200
        body = json.dumps({"ok": code == 200, "degraded": degraded}).encode()
        try:
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass
        with OUT_LOCK:
            OUT.write(json.dumps({"t_ns": t0, "code": code, "degraded": degraded, "tries": tries, "recs": rec_res,
                                  "breakers": {n: b.state for n, b in BREAKERS.items()} if MODE == "resilient" else {}}) + "\n")


class Server(ThreadingHTTPServer):
    request_queue_size = 512
    daemon_threads = True


Server(("127.0.0.1", PORT), H).serve_forever()
