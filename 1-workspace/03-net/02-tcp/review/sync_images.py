"""後輩の山田さんが書いた、メニューの画像を店に配るプログラム（A01-NET-002-R1 で調べる対象）。

山田さんの報告：「遠い店（往復150ミリ秒）だけ、画像50枚の取得に時間がかかります。
近い店は速いので、遠い店の回線が細いのだと思います。回線を太いもの（50Mbps→200Mbps）に変えましょう。
受信バッファは、ブログで見た『64KB にすると安定する』設定にしてあります」

    python3 tools/image_server.py 8000 &
    sh tools/netem.sh 150 50mbit 0
    python3 review/sync_images.py 50
"""

import socket
import sys
import time


def fetch(i):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)      # ブログの設定
    s.connect(("127.0.0.1", 8000))
    s.sendall(f"GET /img/{i} HTTP/1.1\r\nHost: shop\r\nConnection: close\r\n\r\n".encode())
    data = b""
    while True:
        b = s.recv(65536)
        if not b:
            break
        data += b
    s.close()
    return len(data.partition(b"\r\n\r\n")[2])


def main(n="50"):
    t0 = time.perf_counter()
    total = sum(fetch(i) for i in range(int(n)))
    dt = time.perf_counter() - t0
    print(f"{n}枚 {total:,}バイト {dt:.1f}秒（{total * 8 / dt / 1e6:.1f}Mbps）")


if __name__ == "__main__":
    main(*sys.argv[1:])
