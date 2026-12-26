"""練習用の注文の API（とても小さい HTTP のサーバー）。処理の時間をログに書く。

    python3 tools/server.py 8080 server.log
"""

import socketserver
import sys
import time


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        while True:
            line = self.rfile.readline()
            if not line:
                return
            while self.rfile.readline() not in (b"\r\n", b"\n", b""):
                pass
            t0 = time.perf_counter()
            body = b'{"status":"ok","menu":[' + b",".join(b'{"code":%d,"price":%d}' % (i, 300 + i) for i in range(600)) + b"]}"   # 約20KB
            time.sleep(0.002)                       # 注文の処理（約2ミリ秒）
            ms = (time.perf_counter() - t0) * 1000
            self.server.log.write(f"{time.time():.6f} {line.split()[1].decode()} {ms:.1f}ms\n")
            self.server.log.flush()
            self.wfile.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(body) + body)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main(port="8080", log="server.log"):
    with Server(("127.0.0.1", int(port)), Handler) as srv:
        srv.log = open(log, "a", encoding="utf-8")
        srv.serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
