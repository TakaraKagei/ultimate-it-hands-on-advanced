"""練習用のアクセスログ（1行に1つの JSON）を作る。乱数の種を決めてあるので、毎回同じ。

    python3 tools/make_log.py 1000000          # out/access.jsonl
"""

import json
import random
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "out"
PATHS = ["/menu", "/menu/item", "/cart", "/order", "/order/status", "/login", "/points", "/stores"]


def lines(n, seed=1):
    rng = random.Random(seed)
    for i in range(int(n)):
        store = f"S{rng.randrange(30):02d}"
        ms = int(rng.lognormvariate(4.0, 0.7)) + (800 if store == "S07" and rng.random() < 0.1 else 0)
        yield json.dumps({"t": 1764547200 + i // 10, "store": store, "path": rng.choice(PATHS),
                          "status": rng.choices([200, 304, 404, 500], [90, 6, 3, 1])[0],
                          "ms": min(ms, 5000), "member": f"M{rng.randrange(50000):05d}"})


def main(n=1000000):
    OUT.mkdir(exist_ok=True)
    with (OUT / "access.jsonl").open("w", encoding="utf-8") as f:
        for line in lines(n):
            f.write(line + "\n")
    print(f"書きました：{OUT}/access.jsonl（{n}行）")


if __name__ == "__main__":
    main(*sys.argv[1:])
