"""12-03 の実験：3 台のメニュー API に 6,000 回アクセスし、時間を測って /metrics を集める。

    python 12-ops/03-histogram/tools/hist_lab.py

a・b はふつう。c はときどき止まる。アクセスは a 45%・b 45%・c 10% に分ける。
結果：fixtures/latency.jsonl（利用者の側で測った時間）・fixtures/metrics-<名前>.txt。終わったら 3 台とも止める。
"""

import json
import random
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
SERVERS = {"a": (8721, "normal"), "b": (8722, "normal"), "c": (8723, "pause")}


def hit(inst):
    t = time.perf_counter()
    with urllib.request.urlopen(f"http://127.0.0.1:{SERVERS[inst][0]}/menu", timeout=10) as r:
        r.read()
    return {"instance": inst, "ms": round((time.perf_counter() - t) * 1000, 2)}


if __name__ == "__main__":
    procs = [subprocess.Popen([sys.executable, str(L / "app" / "menu_api.py"), n, str(p), k]) for n, (p, k) in SERVERS.items()]
    try:
        time.sleep(1.0)
        rng = random.Random(3)
        plan = rng.choices(["a", "b", "c"], weights=[45, 45, 10], k=6000)
        with ThreadPoolExecutor(max_workers=16) as pool:
            res = list(pool.map(hit, plan))
        for n, (p, _) in SERVERS.items():
            with urllib.request.urlopen(f"http://127.0.0.1:{p}/metrics", timeout=5) as r:
                (L / "fixtures" / f"metrics-{n}.txt").write_text(r.read().decode(), encoding="utf-8")
    finally:
        for p in procs:
            p.terminate()
            p.wait()
    (L / "fixtures" / "latency.jsonl").write_text("".join(json.dumps(x) + "\n" for x in res), encoding="utf-8")
    ms = sorted(x["ms"] for x in res)
    print(f"{len(res)} 回。p50 {ms[2999]}ms、p99 {ms[5939]}ms")
