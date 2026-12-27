"""自分の spec/estimate.py で、ピークと台数を出し、前提が変わったら台数がどう変わるかを見る。

    python 17-cap/day/tools/run_estimate.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L / "spec"))
import estimate  # noqa: E402

a = json.loads((L / "fixtures" / "assumptions.json").read_text(encoding="utf-8"))
nfr = estimate.estimate(a)
print("== 見積もり")
for k, v in nfr.items():
    print(f"  {k:<16} {v}")

print("\n== 前提が変わると、何台いるか（いちばん混む 1 秒の倍率 × 当日アプリを開く割合）")
spikes = [1.0, 1.5, 2.0, 3.0]
shares = [0.15, 0.25, 0.35]
grid = {}
print("  開く割合＼倍率 " + "".join(f"{s:>8}" for s in spikes))
for sh in shares:
    row = []
    for sp in spikes:
        n = estimate.estimate({**a, "spike": sp, "open_share": sh})
        row.append(n["servers"])
        grid[f"{sh}-{sp}"] = {"peak_rps": n["peak_rps"], "servers": n["servers"]}
    print(f"  {sh:<14}" + "".join(f"{v:>8}" for v in row))
(L / "out").mkdir(exist_ok=True)
(L / "out" / "estimate.json").write_text(json.dumps({"nfr": nfr, "grid": grid}, ensure_ascii=False))
