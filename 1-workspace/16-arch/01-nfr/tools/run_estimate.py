"""前提と、1 日の頼みの記録から、見積もりを出して比べる。

    python 16-arch/01-nfr/tools/run_estimate.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import estimate as e  # noqa: E402
import slo  # noqa: E402

PER_SERVER = 400   # 1 台が受けられる 1 秒あたりの頼み（負荷試験で測った値という前提）
F = L / "fixtures"
a = e.load_assumptions(F / "assumptions.json")
day = e.daily_requests(a)
avg = e.avg_rps(day)
per_min = e.load_series(F / "requests_per_min.csv")
per_sec = e.load_series(F / "noon_per_sec.csv")
out = {"daily": day, "measured_daily": sum(per_min), "avg_rps": avg, "per_min": per_min, "noon_per_sec": per_sec}
rows = [("平均 × 3（よくある勘）", avg * a["peak_factor_guess"]),
        ("1 分ごとの記録の山", e.peak_rps(per_min, 60)),
        ("1 秒ごとの記録の山", e.peak_rps(per_sec, 1)),
        ("1 秒ごとの p99", e.percentile(per_sec, 99))]
print(f"1 日の頼み：見積もり {day:,.0f}・記録 {sum(per_min):,}")
print(f"平均：{avg:.1f} 件/秒\n")
out["peaks"] = []
for name, rps in rows:
    n = e.servers_needed(rps, PER_SERVER)
    out["peaks"].append({"name": name, "rps": rps, "servers": n})
    print(f"  {name:<16} {rps:8.1f} 件/秒 → {n} 台（1 台 {PER_SERVER} 件/秒・6 割まで・予備 1 台）")
above = sum(1 for x in per_sec if x > (e.servers_needed(e.peak_rps(per_min, 60), PER_SERVER) - 1) * PER_SERVER * 0.6)
print(f"\n1 分の山で決めた台数だと、12 時台に 6 割を超える秒：{above} 秒")
out["seconds_over"] = above
sb = e.storage_bytes(a)
print(f"保存する量（{a['retention_years']} 年・複製 {a['replicas']}）：{e.human(sb)}")
out["storage_bytes"] = sb
print("\n== 可用性")
for t in (0.99, 0.999, 0.9999):
    print(f"  {t:.2%}：30 日で止まってよいのは {slo.downtime_minutes(t):.1f} 分")
chain = {"ロードバランサ": 0.9999, "API": 0.999, "データベース": 0.9995, "決済の外部サービス": 0.999}
s = slo.serial(*chain.values())
print(f"  直列（{'・'.join(chain)}）：{s:.4%}（30 日で {slo.downtime_minutes(s):.0f} 分）")
two_api = slo.serial(0.9999, slo.parallel(0.999, 0.999), 0.9995, 0.999)
print(f"  API を 2 台にすると：{two_api:.4%}（{slo.downtime_minutes(two_api):.0f} 分）")
out["availability"] = {"chain": chain, "serial": s, "two_api": two_api}
(L / "out").mkdir(exist_ok=True)
(L / "out" / "estimate.json").write_text(json.dumps(out, ensure_ascii=False))
