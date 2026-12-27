"""書きこみとキャッシュの順番を全部試し、古い値が残る並び方を数える。複製を主に上げたときに失われる書きこみも数える。

    python 16-arch/02-cache/tools/run_writes.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import writes as w  # noqa: E402

out = {"cases": {}}
pairs = {"読む人と書く人": (("R1", "R2", "R3"), ("W1", "W2")), "書く人 2 人": (("W1", "W2"), ("X1", "X2"))}
for name, (a, b) in pairs.items():
    total = len(w.interleavings(list(a), list(b)))
    print(f"== {name}（混ぜ方 {total} 通り）")
    for s in ("set", "delete", "versioned"):
        bad = w.stale_cases(s, a, b)
        out["cases"].setdefault(name, {"total": total})[s] = bad
        print(f"  {s:<10} 古い値が残る：{len(bad)} 通り  {' / '.join(' '.join(x) for x in bad)}")

rnd = random.Random(1602)
times = sorted(rnd.uniform(0, 60) for _ in range(6000))   # 1 秒に 100 件の書きこみ
print("\n== 30 秒目に主が落ち、複製を主に上げる（1 秒に 100 件書いている）")
out["failover"] = {}
for lag in (0.001, 0.05, 0.5, 2.0):
    n = len(w.lost_on_failover(times, lag, 30.0))
    out["failover"][str(lag)] = n
    print(f"  複製の遅れ {lag * 1000:>6.0f} ms：失われる書きこみ {n} 件")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "writes.json").write_text(json.dumps(out, ensure_ascii=False))
