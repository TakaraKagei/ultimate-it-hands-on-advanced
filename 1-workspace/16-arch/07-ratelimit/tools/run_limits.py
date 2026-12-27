"""自分の ratelimit.py・shed.py で試す。

1. 固定ウィンドウ（1 分 100 回）とトークンバケット（1 分 100 回ぶん・最大 100）に、59〜61 秒で頼みを集中させる
2. 1 秒に 100 件処理できる注文 API に、ふつうのアプリ 50 台（合計 1 秒 60 件）と、
   10〜40 秒の間だけ 1 秒 200 件送る、こわれたアプリ（app-3.9）1 台が来る。60 秒間。

    python 16-arch/07-ratelimit/tools/run_limits.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import ratelimit  # noqa: E402
import shed  # noqa: E402

out = {}
print("== 1. 区切りの前後に集中させる（1 分 100 回まで）")
times = [59.0 + i * 0.01 for i in range(201)]          # 59.00〜61.00 秒に 201 回
fw = ratelimit.FixedWindow(100, 60)
tb = ratelimit.TokenBucket(100 / 60, 100)
a_fw = [t for t in times if fw.allow(t)]
a_tb = [t for t in times if tb.allow(t)]
out["boundary"] = {"fixed": len(a_fw), "bucket": len(a_tb),
                   "fixed_max60": ratelimit.max_in_any(a_fw, 60), "bucket_max60": ratelimit.max_in_any(a_tb, 60)}
print(f"  固定ウィンドウ：2 秒で {len(a_fw)} 回通した（どの 60 秒にも最大 {out['boundary']['fixed_max60']} 回）")
print(f"  トークンバケット：2 秒で {len(a_tb)} 回通した（どの 60 秒にも最大 {out['boundary']['bucket_max60']} 回）")

rnd = random.Random(7)
arrivals = []
normal = [f"app-{i:02d}" for i in range(50)]
for c in normal:
    t = rnd.uniform(0, 1)
    while t < 60:
        arrivals.append((t, c))
        t += rnd.expovariate(1.2)
t = 10.0
while t < 40:
    arrivals.append((t, "app-3.9"))
    t += rnd.expovariate(200)

print("\n== 2. こわれたアプリ 1 台が、1 秒 200 件送る（処理できるのは 1 秒 100 件）")
out["overload"] = {}
for mode in shed.MODES:
    r = shed.simulate(mode, arrivals, capacity=100, queue_limit=50, deadline=1.0, client_rate=5, client_burst=10)
    n = shed.summarize(r, normal)
    b = shed.summarize(r, ["app-3.9"])
    line = {}
    for sec in range(60):
        ok = tot = 0
        for c in normal:
            for at, o in r["clients"][c]["log"]:
                if sec <= at < sec + 1:
                    tot += 1
                    ok += o == "ok"
        line[sec] = round(100 * ok / tot, 1) if tot else None
    out["overload"][mode] = {"normal": n, "bad": b, "wasted": r["wasted"], "timeline": line}
    p99 = f"{n['p99'] * 1000:.0f} ms" if n["p99"] is not None else "-"
    print(f"  {mode:<11} ふつうのアプリ 成功 {n['ok']}/{n['sent']}（{100 * n['ok'] / n['sent']:.1f}%）・断られた {n['rejected']}・"
          f"あきらめた {n['timeout']}・成功の p99 {p99}｜こわれたアプリ 通った {b['ok']}/{b['sent']}｜無駄な処理 {r['wasted']}")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "limits.json").write_text(json.dumps(out, ensure_ascii=False))
