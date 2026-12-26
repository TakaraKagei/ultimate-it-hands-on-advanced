"""09-05 の分析：自分の estimate.py で見積もり、watch.py で 12 月の請求の明細を調べる。

    python 09-cloud/05-cost/tools/cost_report.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import estimate  # noqa: E402
import watch  # noqa: E402

FX = L / "fixtures"


def main():
    m = json.loads((FX / "measured.json").read_text())
    p = json.loads((FX / "prices.json").read_text(encoding="utf-8"))
    t = json.loads((FX / "traffic.json").read_text(encoding="utf-8"))
    print("[見積もり]（練習用の単価）")
    for name, mode, lv, nat_gb in [("直す前", "plain", "DEBUG", 12400), ("直した後", "tuned", "INFO", 600)]:
        u = {"compute_hours": {"web.small": 4 * 720}, "nat_hours": 2 * 720, "nat_gb": nat_gb,
             "transfer_gb": estimate.monthly_transfer_gb(m, mode, t),
             "log_gb": estimate.monthly_log_gb(m["log_bytes_per_request"][lv], t["api_requests"]), "storage_gb": 260}
        r = estimate.estimate(u, p)
        print(f"  {name}：{r['total']:,} 円  {r['items']}")
    rows = watch.load(FX / "billing_2026-12.csv")
    s = watch.daily(rows)
    b = json.loads((FX / "budget.json").read_text())
    print("\n[12月の請求]（練習用に作った明細）")
    print(f"  25日までの実績：{sum(s.values()):,} 円")
    print(f"  合計で急に増えた日：{watch.anomalies(s)}")
    for day, key, base, now in watch.changes(rows):
        print(f"  {day} から {key}：{base:,} 円/日 → {now:,} 円/日")
    f = watch.forecast_month_end(s, b["days_in_month"])
    print(f"  月末の予想：{f:,} 円（11月の {f / b['november_total_yen']:.1f} 倍）")
    print(f"  予算の知らせ：{watch.budget_alerts(sum(s.values()), f, b['budget_yen'], b['alerts'])}")
    print(f"  タグのない費用の割合：{watch.untagged_share(rows)}")


if __name__ == "__main__":
    main()
