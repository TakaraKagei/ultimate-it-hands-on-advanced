"""クラスターの中から、決まった速さでアクセスを送る（教材用）。

    python load.py <URL> <段階>      例：python load.py http://web/work?ms=20 "12:180,4:120,0:60"

段階は「1 秒あたりの数:秒」をカンマでつなぐ。返事を待たずに次を送る（開いた負荷）ので、
サーバーが遅くなっても、送る速さは変わらない。
"""

import sys
import threading
import time
import urllib.request

url, plan = sys.argv[1], [tuple(float(x) for x in s.split(":")) for s in sys.argv[2].split(",")]
ok, ng = [0], [0]


def one():
    try:
        urllib.request.urlopen(url, timeout=10).read()
        ok[0] += 1
    except Exception:
        ng[0] += 1


for rate, sec in plan:
    end = time.time() + sec
    nxt = time.time()
    while time.time() < end:
        if rate > 0:
            threading.Thread(target=one, daemon=True).start()
            nxt += 1 / rate
            time.sleep(max(0, nxt - time.time()))
        else:
            time.sleep(min(1, end - time.time()))
    print(f"stage {rate}/s {sec}s ok={ok[0]} ng={ng[0]}", flush=True)
time.sleep(5)
