"""人気のキーの期限が切れた瞬間に、300 人が同時に読みに来たら？　3 つのやり方を比べる。
もう 1 つ、1,000 個のキーを同時に入れたとき、期限をずらすかどうかでデータベースへの読み込みがどう変わるかも数える。

    python 16-arch/02-cache/tools/run_herd.py
"""

import json
import random
import sys
import threading
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import cache as C  # noqa: E402
from fakedb import FakeDB  # noqa: E402

N = 300
KEY = "menu:today"


def pct(v, p):
    s = sorted(v)
    return s[max(1, -(-p * len(s) // 100)) - 1]


def herd(mode):
    db = FakeDB()
    cache = C.TTLCache(stale_sec=60)
    sf = C.SingleFlight() if mode != "そのまま" else None
    cache.set(KEY, "きのうのメニュー", ttl=0.0001)   # 期限が切れた直後
    time.sleep(0.01)
    lat, go = [], threading.Event()
    lock = threading.Lock()

    def user():
        go.wait()
        t0 = time.perf_counter()
        C.read_through(cache, KEY, db.load, ttl=60, sf=sf, stale_ok=(mode == "古い値で答える"))
        with lock:
            lat.append((time.perf_counter() - t0) * 1000)
    ts = [threading.Thread(target=user) for _ in range(N)]
    for t in ts:
        t.start()
    go.set()
    for t in ts:
        t.join()
    time.sleep(0.1)
    return {"queries": db.queries, "max_waiting": db.max_waiting, "p50": pct(lat, 50), "p99": pct(lat, 99), "max": max(lat)}


out = {"herd": {}}
for mode in ("そのまま", "1 回にまとめる", "古い値で答える"):
    r = herd(mode)
    out["herd"][mode] = r
    print(f"{mode:<8}：DB への読み込み {r['queries']:>3} 回・待った最大 {r['max_waiting']:>3}・p50 {r['p50']:7.1f} ms・p99 {r['p99']:7.1f} ms")

# 期限のずれ：1,000 個を 0 秒に入れ、期限 300 秒。切れたら次の読み込みで入れ直す、を 30 分。1 秒ごとの読み込みの数
rnd = random.Random(1602)
for name, jitter in (("ずらさない", 0.0), ("±10% ずらす", 0.10)):
    expire = [C.jittered_ttl(300, jitter, rnd) for _ in range(1000)]
    per_sec = [0] * 1800
    for e in expire:
        while e < 1800:
            per_sec[int(e)] += 1
            e += C.jittered_ttl(300, jitter, rnd)
    out.setdefault("jitter", {})[name] = per_sec
    print(f"{name}：1 秒にいちばん多い読み込み {max(per_sec)} 回")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "herd.json").write_text(json.dumps(out, ensure_ascii=False))
