"""練習用の L4 ロードバランサ（TCP の接続ごとに、順番に振り分ける。HTTP の中身は見ない）。

    python3 tools/l4.py 8100 9001,9002,9003
"""

import itertools
import socket
import sys
import threading


def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def main(port, backends):
    nxt = itertools.cycle(backends.split(","))
    srv = socket.create_server(("127.0.0.1", int(port)), backlog=256)
    print(f"L4 ロードバランサ :{port} → {backends}（接続ごとに順番）", flush=True)
    while True:
        c, _ = srv.accept()
        b = next(nxt)
        try:
            s = socket.create_connection(("127.0.0.1", int(b)))
        except OSError:
            c.close()
            continue
        for x, y in ((c, s), (s, c)):
            threading.Thread(target=pipe, args=(x, y), daemon=True).start()


if __name__ == "__main__":
    main(*sys.argv[1:])
