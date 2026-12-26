"""ホストで動かす：山田さんの SQL の問題を練習データ（SQLite）で確かめ、PostgreSQL で速さを比べて window.json に書く。"""

import json
import re
import shutil
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace" / "07-db" / "03-window"
sys.path.insert(0, str(WS / "tools"))
import sample_db  # noqa: E402

res = {"sqlite": sqlite3.sqlite_version}
db = sample_db.connect()
review = (WS / "review" / "yamada_report.sql").read_text(encoding="utf-8")
body = "\n".join(line for line in review.splitlines() if not line.startswith("--")).strip().rstrip(";")
try:
    db.execute(body).fetchall()
    res["as_written"] = "ok"
except sqlite3.Error as e:
    res["as_written"] = f"{type(e).__name__}: {e}"

# WHERE を外して、1つずつ確かめる
fixed = re.sub(r"where rank_in_day <= 3\s*", "", body)
cur = db.execute(fixed)
cols = [c[0] for c in cur.description]
rows = [dict(zip(cols, r)) for r in cur.fetchall()]
by = {(r["store_id"], r["day"]): r for r in rows}
s3 = by[(3, "2026-12-12")]
res["lag_gap"] = {"store3_12_12_diff": s3["diff_from_yesterday"],
                  "prev_row_day": "2026-12-09", "sales_12_09": by[(3, "2026-12-09")]["sales"], "sales_12_12": s3["sales"]}
store1_total = sum(r["sales"] for r in rows if r["store_id"] == 1)
res["running_total"] = {"store1_last_running": by[(1, "2026-12-14")]["running_total"], "store1_true_total": store1_total,
                        "same_day_values": sorted({by[(s, "2026-12-03")]["running_total"] for s in (1, 2, 3)})}
win8 = [by[(1, f"2026-12-{d:02d}")]["sales"] for d in range(7, 15)]
res["avg_7days"] = {"store1_12_14": round(by[(1, "2026-12-14")]["avg_7days"], 1), "mean_of_8_rows": round(sum(win8) / 8, 1),
                    "mean_of_7_rows": round(sum(win8[1:]) / 7, 1)}
res["last_value"] = {"equal_to_sales_rows": sum(r["month_end_sales"] == r["sales"] for r in rows), "rows": len(rows)}
res["rank_ties"] = [r for r in db.execute("select day, sales, count(*) from daily_sales group by day, sales having count(*) > 1")]

# PostgreSQL での速さ（bench.py。模範解答の reports.sql を置いて測る）
target = WS / "reports.sql"
had = target.exists()
if not had:
    shutil.copy(HERE.parent / "reports.sql", target)
try:
    import bench
    bench.main()
    res["postgres"] = json.loads((WS / "out" / "bench.json").read_text())
finally:
    if not had:
        target.unlink()
sys.path.insert(0, str(WS.parents[0]))
from pg import sql  # noqa: E402
res["postgres"]["version"] = sql("show server_version")
plan = sql("explain select store_id, day, sum(sales) over (partition by store_id order by day) from daily_sales")
res["postgres"]["window_plan"] = plan.splitlines()

(HERE / "window.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
