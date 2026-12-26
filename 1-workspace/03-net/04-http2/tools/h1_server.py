"""練習用の HTTP/1.1 サーバー（keep-alive）。h2_server.py と同じ大きさの「画像」を返す。

    python3 tools/h1_server.py 8081 [画像の大きさ（バイト）]
"""

import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SIZE = 30_000


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True      # 小さな書き込みを待たせない（本物のサーバーも、ふつうこうする）

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(SIZE))
        self.end_headers()
        self.wfile.write(bytes(SIZE))

    def log_message(self, *a):
        pass


def main(port="8081", size=str(SIZE)):
    global SIZE
    SIZE = int(size)
    print(f"HTTP/1.1 待ち受け中 :{port} 画像 {SIZE:,} バイト", flush=True)
    ThreadingHTTPServer(("0.0.0.0", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
