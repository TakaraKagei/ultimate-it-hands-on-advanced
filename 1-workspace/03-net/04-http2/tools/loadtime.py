"""画像を N 枚取り、1枚ずつ「取り終えた時刻」を記録する（コンテナの中で）。

    python3 tools/loadtime.py h1   60      # HTTP/1.1・1本の接続で順番に（:8081）
    python3 tools/loadtime.py h1x6 60      # HTTP/1.1・6本の接続（:8081）
    python3 tools/loadtime.py h2   60      # HTTP/2・1本の接続で多重化（:8080。h2frames.py を使う）
    python3 tools/loadtime.py h2 60 8082   # ポートを変える（--fifo のサーバーなど）

結果を1行の JSON で出す：{"mode", "total", "done": [1枚ずつ取り終えた秒（始めてから）]}
"""

import http.client
import json
import queue
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def h1(n, workers=6, port=8081):
    q = queue.Queue()
    for i in range(n):
        q.put(i)
    done, t0 = [], time.perf_counter()
    lock = threading.Lock()

    def work():
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        while True:
            try:
                i = q.get_nowait()
            except queue.Empty:
                break
            c.request("GET", f"/img/{i}.png")
            c.getresponse().read()
            with lock:
                done.append(time.perf_counter() - t0)
        c.close()

    ts = [threading.Thread(target=work) for _ in range(workers)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return done, time.perf_counter() - t0


def h2(n, port=8080):
    import h2frames as F

    def lit(s):
        b = s.encode()
        return F.encode_int(len(b), 7) + b

    t0 = time.perf_counter()
    s = socket.create_connection(("127.0.0.1", port))
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    out = F.PREFACE + F.settings({F.INITIAL_WINDOW_SIZE: 1 << 20}) + F.window_update(0, (1 << 30) - 65535)
    for i in range(n):
        hb = b"".join(b"\x00" + lit(k) + lit(v) for k, v in
                      ((":method", "GET"), (":scheme", "http"), (":authority", "127.0.0.1"), (":path", f"/img/{i}.png")))
        out += F.frame(F.HEADERS, F.END_HEADERS | F.END_STREAM, 2 * i + 1, hb)
    s.sendall(out)
    buf, done = b"", []
    while len(done) < n:
        b = s.recv(65536)
        if not b:
            break
        frames, buf = F.read_frames(buf + b)
        for ftype, flags, sid, payload in frames:
            if ftype == F.SETTINGS and not flags & F.ACK:
                s.sendall(F.settings(ack=True))
            elif ftype == F.DATA and flags & F.END_STREAM:
                done.append(time.perf_counter() - t0)
    s.sendall(F.frame(F.GOAWAY, 0, 0, bytes(8)))
    s.close()
    return done, time.perf_counter() - t0


def main(mode="h2", n="60", port=None):
    if mode == "h1":
        done, total = h1(int(n), 1, int(port or 8081))
    elif mode == "h1x6":
        done, total = h1(int(n), 6, int(port or 8081))
    else:
        done, total = h2(int(n), int(port or 8080))
    print(json.dumps({"mode": mode, "total": round(total, 4), "done": [round(x, 4) for x in done]}))


if __name__ == "__main__":
    main(*sys.argv[1:])
