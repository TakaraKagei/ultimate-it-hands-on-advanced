"""間に入って、TLS の握手のバイト列を記録する（練習用の中継）。

    python3 tools/tap.py 9443 8443 out/      # 9443 で受けて 8443 へ中継し、行き・帰りのバイト列を書く

1つの接続ごとに out/c2s-番号.bin（端末→サーバー）と out/s2c-番号.bin（サーバー→端末）を作る。
TLS は中身を暗号にするので、中継しても読めるのは握手の最初の部分だけ。
"""

import os
import socket
import sys
import threading


def pipe(src, dst, f):
    try:
        while True:
            b = src.recv(65536)
            if not b:
                break
            f.write(b)
            f.flush()
            dst.sendall(b)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def main(listen="9443", target="8443", out="out/"):
    os.makedirs(out, exist_ok=True)
    srv = socket.create_server(("127.0.0.1", int(listen)))
    n = 0
    while True:
        c, _ = srv.accept()
        n += 1
        s = socket.create_connection(("127.0.0.1", int(target)))
        fa = open(os.path.join(out, f"c2s-{n}.bin"), "wb")
        fb = open(os.path.join(out, f"s2c-{n}.bin"), "wb")
        threading.Thread(target=pipe, args=(c, s, fa), daemon=True).start()
        threading.Thread(target=pipe, args=(s, c, fb), daemon=True).start()


if __name__ == "__main__":
    main(*sys.argv[1:])
