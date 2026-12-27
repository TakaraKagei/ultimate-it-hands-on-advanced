"""サーバーが 0.1 秒に 10 件（1 秒に 100 件）しか受けられないところへ、1,000 人が一度に送る。
失敗したら再試行する。待ち方 3 つで、呼び出しの合計と、最後の人が終わる時刻を比べる。

    python 16-arch/03-queue/tools/run_retry.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import retry  # noqa: E402

out = {}
for name, st in (("すぐ再試行", "immediate"), ("指数バックオフ", "backoff"), ("バックオフ＋ジッタ", "full_jitter")):
    r = retry.simulate(1000, 10, st, base=0.1, cap=10.0, seed=1603)
    out[name] = r
    print(f"{name:<10} 呼び出し {r['calls']:>6} 回・{f"最後の人が {r['done_at']} 秒で終わった" if not r["left"] else f"600 秒たっても {r['left']} 人が終わらない"}・0.1 秒にいちばん多い {max(r['per_tick'])} 回")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "retry.json").write_text(json.dumps(out, ensure_ascii=False))
