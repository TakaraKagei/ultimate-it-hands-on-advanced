"""昔ながらのやり方（作り物）：cron で 1 つのスクリプトを動かし、上から順に全部やる。

    python 13-data/03-workflow/tools/naive_cron.py 2026-12-01     # 1 日分
    python 13-data/03-workflow/tools/naive_cron.py all            # 4 日分を順に、失敗したら 2 回やり直す

- 失敗したら、その場で全部止まる（やり直しは、最初から全部）
- 売上は out/warehouse_naive.jsonl に「足す」（INSERT）だけ。同じ日を 2 回動かすと、2 回足される
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import pipeline as P  # noqa: E402

ORDER = ["extract_sales", "extract_stores", "extract_weather", "validate", "load", "aggregate", "forecast", "report", "notify"]
OUT = L / "out"


SPENT = [0]


def run_day(day):
    res = {}
    for t in ORDER:
        SPENT[0] += P.DURATION[t]
        res[t] = P.run_task(t, day, {d: res[d] for d in P.DEPS[t]})
        if t == "load":
            with open(OUT / "warehouse_naive.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"date": day, "rows": res[t]["rows"]}) + "\n")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    days = sorted(P.DAILY) if sys.argv[1] == "all" else [sys.argv[1]]
    for day in days:
        for attempt in range(1, 4):
            try:
                run_day(day)
                print(f"{day} 成功（{attempt} 回目）")
                break
            except Exception as e:
                print(f"{day} 失敗（{attempt} 回目）：{type(e).__name__} {e}")
    rows = [json.loads(x) for x in (OUT / "warehouse_naive.jsonl").read_text().splitlines()]
    print(f"動いた時間の合計：{SPENT[0]} 分（仕事の時間を、順に足したもの）")
    print(f"warehouse_naive.jsonl の行：{len(rows)}（日付ごと {dict((d, sum(r['date'] == d for r in rows)) for d in days)}）")
