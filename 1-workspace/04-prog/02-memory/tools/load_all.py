"""今の集計（全部を読みこんでから数える）。

    python3 tools/load_all.py [out/access.jsonl]
"""

import json
import math
import sys
from collections import Counter
from pathlib import Path


def main(path=Path(__file__).resolve().parent.parent / "out/access.jsonl"):
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    by_store = {}
    for r in rows:
        by_store.setdefault(r["store"], []).append(r["ms"])
    result = {}
    for store, ms in sorted(by_store.items()):
        ms.sort()
        result[store] = (len(ms), ms[math.ceil(0.95 * len(ms)) - 1])
    paths = Counter(r["path"] for r in rows)
    print("店", "件数", "p95(ms)")
    for s, (n, p) in list(result.items())[:5]:
        print(s, n, p)
    print("よく使われる道：", paths.most_common(3))
    return result


if __name__ == "__main__":
    main(*sys.argv[1:])
