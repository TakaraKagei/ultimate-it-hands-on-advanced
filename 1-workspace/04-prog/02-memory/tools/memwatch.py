"""関数を動かして、時間とメモリを測る。

    python3 tools/memwatch.py load_all           # tools/load_all.py の main
    python3 tools/memwatch.py stream             # あなたの stream.py の main（作ったあと）

  peak：tracemalloc で数えた、Python が確保したメモリのいちばん多いとき
  maxrss：プロセス全体が使ったメモリのいちばん多いとき（Linux ではキロバイト）
"""

import importlib
import resource
import sys
import time
import tracemalloc
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

if __name__ == "__main__":
    mod = importlib.import_module(sys.argv[1])
    trace = "--no-trace" not in sys.argv
    if trace:
        tracemalloc.start()
    t = time.perf_counter()
    mod.main()
    sec = time.perf_counter() - t
    peak = tracemalloc.get_traced_memory()[1] if trace else 0
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(f"時間 {sec:.2f} 秒　peak {peak / 2**20:.1f} MiB　maxrss {rss / 1024:.1f} MiB")
