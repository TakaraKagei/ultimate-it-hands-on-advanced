"""review/sync_images.py を直したもの（A01-NET-002-R1 の模範解答）。

1. 受信バッファを固定しない（OS が、遅延に合わせて大きくする）
2. 接続を使い回す（HTTP/1.1 の keep-alive）。握手とスロースタートを、画像ごとにくり返さない
3. 6本の接続で同時に取る（ブラウザもよく使うやり方）。往復を待つ時間を重ねる
"""

import http.client
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

local = threading.local()


def fetch(i):
    if not hasattr(local, "conn"):
        local.conn = http.client.HTTPConnection("127.0.0.1", 8000)
    local.conn.request("GET", f"/img/{i}", headers={"Host": "shop"})
    return len(local.conn.getresponse().read())


def main(n="50", workers="6"):
    t0 = time.perf_counter()
    with ThreadPoolExecutor(int(workers)) as ex:
        total = sum(ex.map(fetch, range(int(n))))
    dt = time.perf_counter() - t0
    print(f"{n}枚 {total:,}バイト {dt:.1f}秒（{total * 8 / dt / 1e6:.1f}Mbps）")


if __name__ == "__main__":
    main(*sys.argv[1:])
