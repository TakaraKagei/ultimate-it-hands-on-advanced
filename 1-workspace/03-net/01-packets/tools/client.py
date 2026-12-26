"""練習用の店のアプリ。注文の API を n 回呼び、1回ずつの時間を CSV に書く。

    python3 tools/client.py 8080 200 client.csv

毎回、新しく接続する（店の端末のアプリをまねている）。
"""

import socket
import sys
import time


def request(port, i):
    t0 = time.perf_counter()
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    t1 = time.perf_counter()
    s.sendall(f"GET /menu?req={i} HTTP/1.1\r\nHost: shop\r\n\r\n".encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += s.recv(65536)
    head, _, body = buf.partition(b"\r\n\r\n")
    length = int([h for h in head.split(b"\r\n") if h.lower().startswith(b"content-length")][0].split(b":")[1])
    while len(body) < length:
        body += s.recv(65536)
    s.close()
    t2 = time.perf_counter()
    return (t1 - t0) * 1000, (t2 - t0) * 1000


def main(port="8080", n="200", out="client.csv"):
    port, n = int(port), int(n)
    with open(out, "w", encoding="utf-8") as f:
        f.write("req,start,connect_ms,total_ms\n")
        for i in range(n):
            start = time.time()
            c, t = request(port, i)
            f.write(f"{i},{start:.6f},{c:.1f},{t:.1f}\n")
            time.sleep(0.02)
    print(f"{n}回呼びました → {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
