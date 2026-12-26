"""練習用の、とても小さな HTTP/2 サーバー（暗号なし・h2c。TLS は前のレッスンで見た）。

    python3 tools/h2_server.py 8080 [画像の大きさ（バイト）] [--fifo] [--log]

--fifo：1枚ずつ順に送る（先に頼まれた画像を先に送り終える）。ないときは、全部の画像を少しずつ順番に混ぜる。
--log：受け取ったフレームを表示する。

学習者の h2frames.py（A01-NET-004-H1）を使って、フレームを読み書きする。
どのパスにも、同じ大きさの「画像」を返す（練習用なので、リクエストのヘッダーは読まない）。
curl でつなぐ：  curl --http2-prior-knowledge http://127.0.0.1:8080/img/1.png -o /dev/null
複数のストリームの DATA を、16KB ずつ順番に混ぜて送る（多重化）。流量制御（ウィンドウ）は守る。
"""

import select
import socket
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # 学習者の h2frames.py
import h2frames as F  # noqa: E402

SIZE = 30_000


def serve(conn, size, log, fifo=False):
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    buf = b""
    while len(buf) < len(F.PREFACE):
        b = conn.recv(65536)
        if not b:
            return
        buf += b
    if not buf.startswith(F.PREFACE):
        conn.sendall(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")
        return
    buf = buf[len(F.PREFACE):]
    conn.sendall(F.settings({F.MAX_FRAME_SIZE: 16384}))
    conn_window, init_window, max_frame = 65535, 65535, 16384
    streams = {}          # ストリーム番号 -> [残りのバイト数, ウィンドウ]
    order = []            # 送る順番（順番に回す）
    body = bytes(size)
    while True:
        sending = any(streams[s][0] > 0 and streams[s][1] > 0 for s in order) and conn_window > 0
        r, _, _ = select.select([conn], [], [], 0 if sending else 30)
        if r:
            b = conn.recv(65536)
            if not b:
                return
            frames, buf = F.read_frames(buf + b)
            for f in frames:
                ftype, flags, sid, payload = f
                if log:
                    print("受信", F.describe(f), flush=True)
                if ftype == F.SETTINGS and not flags & F.ACK:
                    s = F.parse_settings(payload)
                    if F.INITIAL_WINDOW_SIZE in s:
                        diff = s[F.INITIAL_WINDOW_SIZE] - init_window
                        init_window = s[F.INITIAL_WINDOW_SIZE]
                        for st in streams.values():
                            st[1] += diff
                    max_frame = s.get(F.MAX_FRAME_SIZE, max_frame)
                    conn.sendall(F.settings(ack=True))
                elif ftype == F.HEADERS:
                    hb = F.response_headers(200, {"content-type": "image/png", "content-length": size})
                    conn.sendall(F.frame(F.HEADERS, F.END_HEADERS, sid, hb))
                    streams[sid] = [size, init_window]
                    order.append(sid)
                elif ftype == F.WINDOW_UPDATE:
                    inc = F.parse_window_update(payload)
                    if sid == 0:
                        conn_window += inc
                    elif sid in streams:
                        streams[sid][1] += inc
                elif ftype == F.PING and not flags & F.ACK:
                    conn.sendall(F.frame(F.PING, F.ACK, 0, payload))
                elif ftype == F.GOAWAY:
                    return
        # 順番に、1つのストリームから最大16KB ずつ送る（--fifo なら、先頭のストリームだけ）
        for sid in list(order[:1] if fifo else order):
            left, win = streams[sid]
            n = min(left, win, conn_window, max_frame, 16384)
            if n <= 0:
                continue
            last = n == left
            conn.sendall(F.frame(F.DATA, F.END_STREAM if last else 0, sid, body[:n]))
            streams[sid][0] -= n
            streams[sid][1] -= n
            conn_window -= n
            if last:
                order.remove(sid)
                del streams[sid]


def main(port="8080", size=str(SIZE), *opts):
    srv = socket.create_server(("0.0.0.0", int(port)))
    how = "1枚ずつ" if "--fifo" in opts else "混ぜて"
    print(f"HTTP/2（h2c）待ち受け中 :{port} 画像 {int(size):,} バイト（{how}送る）", flush=True)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=lambda c=c: (serve(c, int(size), "--log" in opts, "--fifo" in opts), c.close()),
                         daemon=True).start()


if __name__ == "__main__":
    main(*sys.argv[1:])
