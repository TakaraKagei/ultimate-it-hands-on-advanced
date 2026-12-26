"""あなたの並べ替えを、入力の種類と大きさを変えて比べる。

    python3 tools/sortbench.py            # 比べた回数
    python3 tools/sortbench.py --time     # 時間（秒）
"""

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from counted import Counted, wrap  # noqa: E402
from inputs import KINDS, make  # noqa: E402
import sorts  # noqa: E402

ALGOS = {
    "quicksort": lambda a: sorts.quicksort(a),
    "heapsort": lambda a: sorts.heapsort(a),
    "mergesort": lambda a: sorts.mergesort(a),
    "sorted": lambda a: sorted(a),
}
use_time = "--time" in sys.argv
for n in (1000, 4000, 16000):
    print(f"n = {n}")
    for kind in KINDS:
        row = []
        for name, fn in ALGOS.items():
            data = make(kind, n)
            if use_time:
                t = time.perf_counter()
                fn(data)
                row.append(f"{name} {time.perf_counter() - t:7.4f}")
            else:
                data = wrap(data)
                Counted.reset()
                fn(data)
                row.append(f"{name} {Counted.count:>9,}")
        print(f"  {kind:<9}", "  ".join(row))
