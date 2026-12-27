"""A01-CAP-003-H1 模範解答：負荷をかけて、遅さを正しく測る道具。

open_loop：決めた時刻に頼みを出す（前の返事を待たない）。遅さは「出すはずだった時刻」から測る。
closed_loop：返事が来てから次を出す（よくある、まちがえやすい測り方）。サーバーが止まっている間、頼みを出さないので、遅さを小さく見せる。
"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor


def percentile(values, p):
    """p パーセンタイル（最も近い順位の方法）。空なら None。"""
    if not values:
        return None
    s = sorted(values)
    k = max(1, -(-p * len(s) // 100))
    return s[k - 1]


def summarize(results):
    """results：[(状態コード, 秒), ...]。{count, codes, p50_ms, p99_ms, max_ms}。"""
    lat = [t * 1000 for _, t in results]
    codes = {}
    for c, _ in results:
        codes[c] = codes.get(c, 0) + 1
    return {"count": len(results), "codes": codes,
            "p50_ms": percentile(lat, 50), "p99_ms": percentile(lat, 99), "max_ms": max(lat) if lat else None}


def open_loop(send, rate, duration, workers=256):
    """1 秒に rate 件、duration 秒。send(i) は状態コードを返す。遅さ＝返事の時刻 − 出すはずだった時刻。"""
    n = int(rate * duration)
    start = time.perf_counter() + 0.05
    results = []
    lock = threading.Lock()

    def job(i):
        planned = start + i / rate
        wait = planned - time.perf_counter()
        if wait > 0:
            time.sleep(wait)
        try:
            code = send(i)
        except Exception:
            code = "error"
        with lock:
            results.append((code, time.perf_counter() - planned))

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(job, range(n)))
    return results


def closed_loop(send, users, duration):
    """users 人が、返事が来たらすぐ次を出す。遅さ＝返事の時刻 − 実際に出した時刻。"""
    end = time.perf_counter() + duration
    results = []
    lock = threading.Lock()
    counter = iter(range(10**9))

    def user():
        while time.perf_counter() < end:
            i = next(counter)
            t0 = time.perf_counter()
            try:
                code = send(i)
            except Exception:
                code = "error"
            with lock:
                results.append((code, time.perf_counter() - t0))

    ts = [threading.Thread(target=user) for _ in range(users)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return results
