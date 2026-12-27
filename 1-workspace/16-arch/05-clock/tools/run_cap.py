"""こもれびの日の限定ブレンド 50 個を、3 つの店で 20 秒の間に売る（200 件の注文）。
2 秒から 12 秒まで、店 C がほかの 2 店と話せなくなる（分断）。CP と AP で比べる。
最後に、分断がないときの書きこみの時間（PACELC）を比べる。

    python 16-arch/05-clock/tools/run_cap.py
"""

import json
import random
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import cap  # noqa: E402

rnd = random.Random(1605)
req = sorted((rnd.uniform(0, 20), rnd.choice("ABC")) for _ in range(200))
out = {"requests": req, "runs": {}}
for name, part in (("分断なし", None), ("分断あり", (2, 12, {"C"}))):
    for mode in ("CP", "AP"):
        r = cap.simulate(mode, req, 50, part)
        out["runs"][f"{mode}・{name}"] = r
        print(f"{mode}・{name}：売った {r['sold']}（店ごと {r['by_store']}）・売りすぎ {r['oversold']}・"
              f"話せず断った {r['unavailable']}・売り切れ {r['sold_out']}")
rtts = {  # 往復の時間は、仮に置いた値
    "同じ地域の 3 店（往復 2・3 ms）": [2, 3], "東京・大阪・札幌（往復 8・25 ms）": [8, 25], "東京・シンガポール・米国（往復 70・110 ms）": [70, 110]}
out["latency"] = {}
print("\n== 分断がないとき、1 回の書きこみにかかる時間（自分の書きこみ 1 ms）")
for k, v in rtts.items():
    cp, ap = cap.write_latency("CP", 0, majority_rtts=v), cap.write_latency("AP", 0)
    out["latency"][k] = {"CP": cp, "AP": ap}
    print(f"  {k}：CP {cp:.0f} ms・AP {ap:.0f} ms")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "cap.json").write_text(json.dumps(out, ensure_ascii=False))
