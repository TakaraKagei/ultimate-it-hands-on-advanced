"""自分の dag.py・runner.py で、4 日分の夜の処理を動かす。

    python 13-data/03-workflow/tools/run_workflow.py                    # 4 日分（続きがあれば続きから）
    python 13-data/03-workflow/tools/run_workflow.py --fix 2026-12-03   # 送り直された日を、続きから動かす
    python 13-data/03-workflow/tools/run_workflow.py --reset            # out/ を消して、最初から

状態は out/state/<日付>.json、売上は out/warehouse/date=<日付>.json（上書き）に書く。
"""

import shutil
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import dag as D       # noqa: E402
import pipeline as P  # noqa: E402
import runner as R    # noqa: E402

OUT = L / "out"
if "--reset" in sys.argv:
    shutil.rmtree(OUT, ignore_errors=True)
fixed = sys.argv[sys.argv.index("--fix") + 1] if "--fix" in sys.argv else None
if fixed:
    P.DAILY[fixed]["gate"] = "pass"          # 送る側が直して、送り直した
    P.DAILY[fixed]["sales"] = 10_871_300
    P.DAILY[fixed]["files"] = 120
    P.DAILY[fixed]["flaky"] = []

order = D.toposort(P.DEPS)
wall, path = D.critical_path(P.DEPS, P.DURATION)
print(f"順番：{' → '.join(order)}")
print(f"同時に動かせる組：{D.levels(P.DEPS)}")
print(f"1 日の最短：{wall} 分（{' → '.join(path)}）。順に全部なら {sum(P.DURATION.values())} 分")

days = [fixed] if fixed else sorted(P.DAILY)
total = 0
for day in days:
    before = R.load_json(OUT / "state" / f"{day}.json", {})
    if before and all(v["status"] == "success" for v in before.values()):
        print(f"\n== {day}：もう全部終わっている（動かさない）")
        continue
    st = R.run_day(day, P.DEPS, P.run_task, P.TRIGGER, state=before,
                   retry_on=(P.TransientError,), no_retry=(P.DataError,),
                   clear=["extract_sales"] if fixed else [])
    R.save_json(OUT / "state" / f"{day}.json", st)
    m = R.minutes_spent(st, P.DURATION, before)
    total += m
    print(f"\n== {day}：{R.summary(st)}（動いた分 {m}）")
    for t in order:
        v = st[t]
        extra = f"  {v.get('error', '')}" if v["status"] != "success" else ""
        tries = v["attempts"] - before.get(t, {}).get("attempts", 0)
        if v["status"] != "success" or tries > 1:
            print(f"  {t:16s}{v['status']:16s}この回 {tries} 回{extra}")
    if st["load"]["status"] == "success":
        R.write_partition(OUT / "warehouse", day, {"date": day, "rows": st["load"]["result"]["rows"],
                                                    "sales": st["aggregate"]["result"]["sales"] if st["aggregate"]["status"] == "success" else None})

files = sorted(p.name for p in (OUT / "warehouse").glob("*.json")) if (OUT / "warehouse").exists() else []
print(f"\n動いた分の合計：{total}。warehouse のファイル：{files}")
