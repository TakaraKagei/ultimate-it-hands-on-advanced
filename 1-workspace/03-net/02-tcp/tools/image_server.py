"""練習用の、メニューの画像のサーバー。GET /img/<番号> に、200KB の画像（まねたもの）を返す。

    python3 tools/image_server.py 8000
"""

import http.server
import sys

IMG = bytes(range(256)) * 800          # 204,800バイト


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(IMG)))
        self.end_headers()
        self.wfile.write(IMG)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1] if len(sys.argv) > 1 else 8000)), H).serve_forever()
