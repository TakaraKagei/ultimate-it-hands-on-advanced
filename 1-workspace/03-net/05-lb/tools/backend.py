"""練習用の、注文を受けるサーバー（振り分け先）。

    python3 tools/backend.py 9001 [--delay 10] [--pause-every 2 --pause 300]

--delay ミリ秒：1つの注文にかかる時間。
--pause-every 秒・--pause ミリ秒：ときどき、全部の処理が止まる（ガベージコレクションなどのまね）。
POST /order：注文を受け、数える。GET /stats：受けた注文の数と、返事を届けられなかった数。GET /health：元気なら200。
同じフォルダに down-9001 というファイルがあると、/health は503を返す（止めたふり）。
"""

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CFG = {"delay": 10.0, "pause_every": 0.0, "pause": 0.0, "port": 0}
COUNT = {"orders": 0, "lost_replies": 0}
LOCK = threading.Lock()
START = time.monotonic()


def paused_wait():
    if CFG["pause_every"] <= 0:
        return
    t = (time.monotonic() - START) % CFG["pause_every"]
    if t < CFG["pause"] / 1000:
        time.sleep(CFG["pause"] / 1000 - t)          # 止まっている時間が終わるまで待つ


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def reply(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Backend", str(CFG["port"]))
        try:
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            with LOCK:
                COUNT["lost_replies"] += 1             # 処理したのに、返事を受け取る相手がいない
            print(f":{CFG['port']} 返事を送る前に、相手が切った（{self.command} {self.path}）", flush=True)
            self.close_connection = True

    def do_GET(self):
        if self.path == "/health":
            down = os.path.exists(f"down-{CFG['port']}")
            self.reply(503 if down else 200, {"ok": not down})
        elif self.path == "/stats":
            self.reply(200, {"server": CFG["port"], **COUNT})
        else:
            paused_wait()
            time.sleep(CFG["delay"] / 1000)
            self.reply(200, {"server": CFG["port"]})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        self.rfile.read(n)
        paused_wait()
        time.sleep(CFG["delay"] / 1000)
        with LOCK:
            COUNT["orders"] += 1
            k = COUNT["orders"]
        self.reply(200, {"server": CFG["port"], "order": k})

    def log_message(self, *a):
        pass


def main(port, *opts):
    CFG["port"] = int(port)
    o = list(opts)
    for key, name in (("--delay", "delay"), ("--pause-every", "pause_every"), ("--pause", "pause")):
        if key in o:
            CFG[name] = float(o[o.index(key) + 1])
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer.request_queue_size = 256
    print(f"振り分け先 :{port} 処理 {CFG['delay']:g}ミリ秒", flush=True)
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
