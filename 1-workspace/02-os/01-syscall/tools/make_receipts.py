"""練習用のレシートのファイルを作る（架空のデータ）。

    python tools/make_receipts.py data/receipts 2000

data/receipts/ の中に、r00000.json〜 の小さな JSON ファイルを作る。同じ引数なら、毎回同じ中身になる。
"""

import json
import random
import sys
from pathlib import Path


def main(out="data/receipts", n=2000):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2026)
    for i in range(int(n)):
        items = [{"code": rng.choice([101, 102, 201, 202, 301]), "qty": rng.randint(1, 3),
                  "price": rng.choice([380, 450, 480, 520, 560])} for _ in range(rng.randint(1, 4))]
        rec = {"id": i, "store": rng.choice(["駅前店", "公園店", "大学店"]), "items": items}
        (out / f"r{i:05d}.json").write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    print(f"{n}件を {out} に作りました")


if __name__ == "__main__":
    main(*sys.argv[1:])
