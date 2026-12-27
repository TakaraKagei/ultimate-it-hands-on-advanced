"""注文の画面を 127.0.0.1 で出す。メニューの API は、毎回ランダムに 0〜1.2 秒遅れて返る（本物の回線のまね）。

    python 06-web/08-e2e-a11y/tools/serve.py 8765
"""

import json
import random
import sys
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
MENU = [
    {"id": "c1", "name": "ブレンド", "price": 420},
    {"id": "c2", "name": "カフェラテ", "price": 480, "soldOut": True},
    {"id": "c3", "name": "季節のケーキ", "price": 550},
]


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/menu"):
            time.sleep(random.uniform(0, 1.2))
            body = json.dumps(MENU, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(APP)))
    print(f"http://127.0.0.1:{port}/good.html と /yamada.html で開けます", flush=True)
    srv.serve_forever()
