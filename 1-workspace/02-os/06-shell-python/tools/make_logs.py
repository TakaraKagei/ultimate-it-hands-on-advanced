"""42 店のアクセスログ（JSON Lines・作り物）を out/logs/ に作る。全部で 42 万行ほど。

    python 02-os/06-shell-python/tools/make_logs.py

わざと混ぜてあるもの：
- 名前に空白とかっこのあるファイルが 2 つ（古い店の分）
- 空白の入った書き方（"level": "error"）の行が 3 割ほど（書き出した道具が違う）
- 途中で切れた行が 0.1% ほど（書いている途中で止まった）
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

PATHS = ["/api/menu", "/api/order", "/api/pay", "/api/points", "/api/stock"]
BASE_MS = {"/api/menu": 40, "/api/order": 120, "/api/pay": 300, "/api/points": 80, "/api/stock": 60}


def main(out=Path(__file__).resolve().parent.parent / "out" / "logs", per_file=10_000):
    rng = random.Random(6)
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.jsonl"):
        f.unlink()
    names = [f"store-{i:02d}.jsonl" for i in range(1, 41)] + ["store 41 (old).jsonl", "store 42 (old).jsonl"]
    t0 = datetime(2026, 12, 26, 0, 0, 0)
    total = bad = 0
    for i, name in enumerate(names, 1):
        lines = []
        spaced = rng.random() < 0.3
        err_rate = 0.02 if i not in (7, 23) else 0.09
        for k in range(per_file):
            path = rng.choice(PATHS)
            ms = round(rng.lognormvariate(0, 0.5) * BASE_MS[path], 1)
            level = "error" if rng.random() < err_rate else ("warn" if ms > BASE_MS[path] * 3 else "info")
            rec = {"ts": (t0 + timedelta(seconds=k * 8 + i)).isoformat(), "store": i, "level": level,
                   "path": path, "ms": ms, "user": f"u{rng.randrange(1, 5000)}"}
            text = json.dumps(rec, separators=(", ", ": ") if spaced else (",", ":"))
            if rng.random() < 0.001:
                text = text[: rng.randrange(10, len(text) - 5)]
                bad += 1
            lines.append(text)
            total += 1
        (out / name).write_text("\n".join(lines) + "\n")
    print(f"{out} に {len(names)} ファイル、{total:,} 行を作りました（途中で切れた行 {bad} 行）")


if __name__ == "__main__":
    main()
