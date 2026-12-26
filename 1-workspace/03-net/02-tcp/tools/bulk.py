"""大きなデータを送る・受け取る（練習用）。

    python3 tools/bulk.py serve 9000 [trace.jsonl]     # 送る側（サーバー）
    python3 tools/bulk.py get 9000 10000000 [受信バッファのバイト数]

環境変数 UITHO_CC=reno を付けて serve すると、輻輳制御の方式を変えられる（ふつうは cubic）。
serve に trace.jsonl を付けると、同じフォルダの tcpinfo.py（A01-NET-002-H1 で作る）を使って、
送っている間の TCP の様子（cwnd・RTT など）を5ミリ秒ごとに記録する。
"""

import json
import os
import socket
import sys
import threading
import time

CHUNK = b"x" * 65536


def send_all(conn, n, trace=None):
    stop = threading.Event()
    samples = []

    def watch():
        import tcpinfo
        t0 = time.perf_counter()
        while not stop.is_set():
            info = tcpinfo.get(conn)
            info["t_ms"] = (time.perf_counter() - t0) * 1000
            samples.append(info)
            time.sleep(0.005)

    th = None
    if trace:
        th = threading.Thread(target=watch, daemon=True)
        th.start()
    left = n
    while left > 0:
        k = conn.send(CHUNK[:min(left, len(CHUNK))])
        left -= k
    conn.shutdown(socket.SHUT_WR)
    conn.recv(1)                                # 相手が閉じるまで待つ（全部届いた）
    if th:
        stop.set()
        th.join()
        with open(trace, "a", encoding="utf-8") as f:
            f.write(json.dumps({"bytes": n, "samples": samples}) + "\n")


def serve(port, trace=None):
    srv = socket.create_server(("127.0.0.1", int(port)), reuse_port=False)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    while True:
        conn, _ = srv.accept()
        cc = os.environ.get("UITHO_CC")              # 例：reno（輻輳制御の方式を変える）
        if cc:
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_CONGESTION, cc.encode())
        with conn:
            n = int(conn.recv(64).split()[1])
            send_all(conn, n, trace)


def get(port, size, rcvbuf=None):
    s = socket.socket()
    if rcvbuf:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, int(rcvbuf))
    t0 = time.perf_counter()
    s.connect(("127.0.0.1", int(port)))
    s.sendall(f"SIZE {int(size)}\n".encode())
    got = 0
    while True:
        b = s.recv(1 << 20)
        if not b:
            break
        got += len(b)
    s.close()
    dt = time.perf_counter() - t0
    print(f"{got:,}バイト {dt:.3f}秒 {got * 8 / dt / 1e6:.1f}Mbps")
    return dt


if __name__ == "__main__":
    {"serve": serve, "get": get}[sys.argv[1]](*sys.argv[2:])
