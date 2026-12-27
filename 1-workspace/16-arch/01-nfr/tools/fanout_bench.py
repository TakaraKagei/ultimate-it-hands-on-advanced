"""1 回の頼みで、裏の API を N 個同時に呼ぶ（ファンアウト）と、遅さがどう変わるかを測る。
先に latency_server.py を動かしておく。

    python 16-arch/01-nfr/tools/fanout_bench.py
"""

import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
URL = "http://127.0.0.1:8766/"
ROUNDS = 400


def call():
    t0 = time.perf_counter()
    with urllib.request.urlopen(URL, timeout=5) as r:
        r.read()
    return (time.perf_counter() - t0) * 1000


out = {"single_calls": [], "fanout": {}}
with ThreadPoolExecutor(max_workers=32) as ex:
    for _ in range(30):
        call()                       # 温める
    for n in (1, 5, 20):
        totals = []
        for _ in range(ROUNDS):
            t0 = time.perf_counter()
            lat = list(ex.map(lambda _: call(), range(n)))
            totals.append((time.perf_counter() - t0) * 1000)
            if n == 1:
                out["single_calls"].extend(lat)
        out["fanout"][str(n)] = totals
        s = sorted(totals)
        print(f"N={n:>2}：p50 {s[len(s) // 2]:6.1f} ms  p99 {s[int(len(s) * 0.99) - 1]:6.1f} ms  "
              f"100 ms を超えた割合 {sum(t > 100 for t in totals) / len(totals):.1%}")
try:
    import slo
    single = out["single_calls"]
    p_slow = sum(t > 100 for t in single) / len(single)
    print(f"\n1 回の呼び出しで 100 ms を超えた割合：{p_slow:.2%}")
    for n in (1, 5, 20):
        print(f"  N={n:>2}：計算では {slo.p_any_slow(p_slow, n):.1%}・単発の測った値から作ると p99 {slo.fanout_predict(single, n, 4000, 1)['p99']:.1f} ms")
except ImportError:
    print("（slo.py を作ると、計算した値と比べられます）")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "fanout.json").write_text(json.dumps(out))
