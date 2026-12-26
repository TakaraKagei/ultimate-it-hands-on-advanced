"""ロードバランサに、決まった速さで注文を送り、待ち時間を測る（開いた負荷：返事を待たずに次を送る）。

    python3 tools/loadgen.py 8000 150 20             # :8000 に、毎秒150件・20秒、POST /order
    python3 tools/loadgen.py 8000 150 20 --get       # GET にする
    python3 tools/loadgen.py 8000 --keepalive 6 10   # 6本の接続を使い回して、10秒間つぎつぎに送る

結果を1行の JSON で出す：p50・p95・p99（ミリ秒）・失敗の数・振り分け先ごとの数・秒ごとの失敗。
"""

import http.client
import json
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

RESULTS = []
LOCK = threading.Lock()


def one(port, method, t0, sched):
    start = time.perf_counter()
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request(method, "/order", body=b'{"item": 101}' if method == "POST" else None,
                  headers={"Content-Type": "application/json"})
        r = c.getresponse()
        r.read()
        status, backend = r.status, r.getheader("X-Backend", "-")
        c.close()
    except OSError:
        status, backend = 0, "-"
    end = time.perf_counter()
    with LOCK:                                  # 待ち時間は、送るはずだった時刻から数える
        RESULTS.append((sched - t0, (end - sched) * 1000, status, backend))


def open_loop(port, rate, secs, method):
    t0 = time.perf_counter()
    with ThreadPoolExecutor(400) as ex:
        for i in range(int(rate * secs)):
            sched = t0 + i / rate
            delay = sched - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            ex.submit(one, port, method, t0, sched)


def keepalive(port, n, secs):
    stop = time.perf_counter() + secs

    def work():
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        while time.perf_counter() < stop:
            s = time.perf_counter()
            c.request("GET", "/order")
            r = c.getresponse()
            r.read()
            with LOCK:
                RESULTS.append((s, (time.perf_counter() - s) * 1000, r.status, r.getheader("X-Backend", "-")))
        c.close()

    ts = [threading.Thread(target=work) for _ in range(n)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()


def pct(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p / 100 * len(xs)))], 1) if xs else None


def main(port, *args):
    a = list(args)
    if a[0] == "--keepalive":
        keepalive(int(port), int(a[1]), float(a[2]))
    else:
        open_loop(int(port), float(a[0]), float(a[1]), "GET" if "--get" in a else "POST")
    ok = [r for r in RESULTS if r[2] == 200]
    lat = [r[1] for r in ok]
    errs = Counter(int(r[0]) for r in RESULTS if r[2] != 200)
    print(json.dumps({"sent": len(RESULTS), "ok": len(ok), "errors": len(RESULTS) - len(ok),
                      "p50": pct(lat, 50), "p95": pct(lat, 95), "p99": pct(lat, 99), "max": pct(lat, 100),
                      "by_backend": dict(sorted(Counter(r[3] for r in ok).items())),
                      "errors_per_sec": dict(sorted(errs.items()))}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
