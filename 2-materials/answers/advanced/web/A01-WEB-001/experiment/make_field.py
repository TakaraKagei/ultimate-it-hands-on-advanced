"""レビュー用の、利用者のブラウザで測った値（のつもり）を作る。乱数の種を決めてあるので、毎回同じ。

    python3 2-materials/answers/advanced/web/A01-WEB-001/experiment/make_field.py
"""

import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[6] / "1-workspace/06-web/01-browser/review/field.csv"
rng = random.Random(7)
rows = []
for i in range(400):
    mobile = rng.random() < 0.7
    if mobile:
        lcp = rng.lognormvariate(7.62, 0.5)
        inp = rng.lognormvariate(5.0, 0.6)
        cls = max(0.0, rng.gauss(0.07, 0.06)) + (0.14 if rng.random() < 0.3 else 0)
    else:
        lcp = rng.lognormvariate(6.95, 0.35)
        inp = rng.lognormvariate(4.3, 0.45)
        cls = max(0.0, rng.gauss(0.03, 0.02))
    rows.append({"id": i + 1, "device": "mobile" if mobile else "desktop", "lcp_ms": round(lcp),
                 "inp_ms": round(inp), "cls": round(cls, 3)})
with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("書きました：", OUT)
