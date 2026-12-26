"""自分の schema.py・quality.py で、届いた 4 日分を、関所（ゲート）を通して取りこむ。

    python 13-data/02-quality/tools/ingest.py              # 関所あり
    python 13-data/02-quality/tools/ingest.py --no-gate    # 関所なし（何でも取りこむ）

取りこんだ行は out/warehouse.csv、外した行は out/quarantine/<日付>.csv に書く。
最後に、取りこんだデータで、次の日の店舗ごとの売上を予測する。
"""

import csv
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import quality as Q  # noqa: E402
import schema as S   # noqa: E402

F, OUT = L / "fixtures", L / "out"
gate_on = "--no-gate" not in sys.argv
stores = {int(r["store_id"]) for r in S.read(F / "stores.csv")[1]}
hist = Q.to_num(S.read(F / "history.csv")[1])
base = Q.forecast(hist)
OUT.mkdir(exist_ok=True)
(OUT / "quarantine").mkdir(exist_ok=True)
taken = []

for path in sorted((F / "incoming").glob("*.csv")):
    day = path.stem
    header, rows = S.read(path)
    print(f"\n== {day}（{len(rows)} 行）")
    if not gate_on:
        try:
            batch = Q.to_num(rows)
        except (KeyError, ValueError) as e:
            print(f"  取りこめずに止まった：{type(e).__name__} {e}")
            continue
        taken += batch
        print(f"  {len(batch)} 行を、確かめずに取りこんだ")
        continue
    h = S.check_header(header)
    if h["missing"] or h["extra"]:
        print(f"  止める：列が違う {h}")
        continue
    probs = S.validate(rows, stores)
    good, bad = S.split(rows, probs)
    if bad:
        with open(OUT / "quarantine" / f"{day}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=header)
            w.writeheader()
            w.writerows(bad)
        print(f"  行の問題 {len(probs)} 件 → {len(bad)} 行を外した：{S.summary(probs)}")
    batch = Q.to_num(good)
    res = Q.run_checks(batch, hist + taken, stores, day)
    for name, sev, detail in res:
        print(f"  {sev:5s} {name}: {detail}")
    decision = Q.gate(res)
    print(f"  判定：{decision}")
    if decision != "stop":
        taken += batch

with open(OUT / "warehouse.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["date", "store_id", "category", "qty", "sales"])
    w.writeheader()
    w.writerows(taken)
fc = Q.forecast(hist + taken)
print(f"\n取りこんだ行：{len(taken)}。次の日の予測の合計：{sum(fc.values()):,} 円（11 月だけなら {sum(base.values()):,} 円）")
print(f"店舗 77 の予測：{fc[77]:,} 円（11 月だけなら {base[77]:,} 円）")
