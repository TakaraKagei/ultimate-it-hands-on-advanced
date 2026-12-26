"""店のレジ（練習用）。本店のメニューの API に、いろいろな大きさのメニューを取りに行き、ログを書く。

    ip netns exec store007 python3 tools/pos_client.py 10.0.1.10 store-007 out/pos-007.log [回数] [タイムアウト秒]

ログの1行：2026-12-25T12:00:01.123 store-007 req=007-0001 GET /menu?size=1200 result=ok status=200 bytes=1200 ms=3.2
          2026-12-25T12:00:02.456 store-007 req=007-0002 GET /menu?size=24000 result=timeout after=5.0s
"""

import socket
import sys
import time
from datetime import datetime

SIZES = [300, 800, 1200, 1300, 1400, 2000, 6000, 24000, 80000]


def fetch(host, store, req, size, timeout):
    t0 = time.monotonic()
    s = socket.create_connection((host, 8080), timeout=timeout)
    try:
        s.settimeout(timeout)
        s.sendall(f"GET /menu?size={size} HTTP/1.1\r\nHost: menu\r\nX-Request-Id: {req}\r\n"
                  f"X-Store: {store}\r\nConnection: close\r\n\r\n".encode())
        data = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
    finally:
        s.close()
    head, _, body = data.partition(b"\r\n\r\n")
    status = int(head.split()[1])
    return status, len(body), (time.monotonic() - t0) * 1000


def main(host, store, log, n="18", timeout="5"):
    num = store.split("-")[1]
    with open(log, "a", encoding="utf-8") as f:
        for i in range(int(n)):
            size = SIZES[i % len(SIZES)]
            req = f"{num}-{i + 1:04d}"
            ts = datetime.now().isoformat(timespec="milliseconds")
            t0 = time.monotonic()
            try:
                status, nbytes, ms = fetch(host, store, req, size, float(timeout))
                line = f"{ts} {store} req={req} GET /menu?size={size} result=ok status={status} bytes={nbytes} ms={ms:.1f}"
            except (socket.timeout, TimeoutError):
                line = f"{ts} {store} req={req} GET /menu?size={size} result=timeout after={time.monotonic() - t0:.1f}s"
            except OSError as e:
                line = f"{ts} {store} req={req} GET /menu?size={size} result=error {type(e).__name__}"
            f.write(line + "\n")
            f.flush()
            print(line, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
