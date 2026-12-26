"""コンテナの中で、並べ替えを測る（exp_algo.py が呼ぶ）。"""

import json
import random
import resource
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path("/repo")
WS = ROOT / "1-workspace/04-prog/04-algo"
ANS = ROOT / "2-materials/answers/advanced/prog/A01-PROG-004"
sys.path[:0] = [str(WS / "tools"), str(WS / "review"), str(ANS), str(Path(__file__).parent)]
import growth  # noqa: E402
import sort_fixed  # noqa: E402
import sorts  # noqa: E402
from counted import Counted, wrap  # noqa: E402
from inputs import KINDS, make  # noqa: E402

NS = [1000, 2000, 4000, 8000, 16000]


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return time.perf_counter() - t, out


def main():
    import sort_orders  # 上限を10万にする
    res = {"python": sys.version.split()[0], "default_recursionlimit": 1000}

    # 1. 比べた回数（入力の種類 × 大きさ）
    algos = {"quicksort": sorts.quicksort, "heapsort": sorts.heapsort, "mergesort": sorts.mergesort, "sorted": sorted}
    cmp = {}
    for name, fn in algos.items():
        for kind in KINDS:
            row = []
            for n in NS:
                a = wrap(make(kind, n))
                Counted.reset()
                fn(a)
                row.append(Counted.count)
            cmp[f"{name}/{kind}"] = row
    res["comparisons"] = cmp
    res["guess"] = {k: growth.guess(NS, v) for k, v in cmp.items()}

    # 2. 山田さんの版（時刻のキー）：ばらばら・並んでいる
    yam = {}
    for kind in ("random", "sorted"):
        row = []
        for n in [1000, 2000, 4000, 8000]:
            orders = [{"t": t, "id": i} for i, t in enumerate(make(kind, n))]
            tracemalloc.start()
            sec, out = timed(lambda: sort_orders.daily(orders))
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            assert [o["t"] for o in out] == sorted(o["t"] for o in orders)
            row.append({"n": n, "s": round(sec, 4), "peak_mib": round(peak / 2**20, 1)})
        yam[kind] = row
    res["yamada"] = yam
    res["yamada_guess_sorted"] = growth.guess([r["n"] for r in yam["sorted"]], [r["s"] for r in yam["sorted"]])
    res["yamada_slope_sorted"] = round(growth.slope([r["n"] for r in yam["sorted"]], [r["s"] for r in yam["sorted"]]), 2)

    # 上限が1000のままだと
    code = ("import sys; sys.path.insert(0, %r); import sort_orders; sys.setrecursionlimit(1000);"
            "o=[{'t':i} for i in range(2000)]\ntry:\n sort_orders.daily(o); print('ok')\n"
            "except RecursionError as e: print('RecursionError:', e)") % str(WS / "review")
    res["yamada_limit1000"] = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip()

    # 1か月分（並んでいる 60,000 件）を、別のプロセスで（時間とメモリ）
    code = ("import sys,time,resource; sys.path.insert(0, %r); import sort_orders;"
            "o=[{'t':i} for i in range(%d)]; t=time.perf_counter(); sort_orders.daily(o);"
            "print(round(time.perf_counter()-t,2), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)")
    month = {}
    for n in (20000, 40000):
        out = subprocess.run([sys.executable, "-c", code % (str(WS / "review"), n)], capture_output=True, text=True)
        month[n] = out.stdout.strip() or ("exit %d %s" % (out.returncode, out.stderr.strip()[-200:]))
    res["yamada_month"] = month

    # 3. 直した版
    fixed = {}
    for kind in ("random", "sorted"):
        orders = [{"t": t, "id": i} for i, t in enumerate(make(kind, 40000))]
        sec, out = timed(lambda: sort_fixed.daily(orders))
        fixed[kind] = round(sec, 4)
    res["fixed_40000_s"] = fixed
    # 同じ時刻のとき、元の順を保つか
    orders = [{"t": t, "id": i} for i, t in enumerate(make("few", 2000))]
    res["stable"] = {"yamada": [o["id"] for o in sort_orders.daily(orders)] == [o["id"] for o in sort_fixed.daily(orders)]}

    # 4. 時間（ふつうの整数、n=200000）
    tm = {}
    for kind in ("random", "sorted", "few"):
        for name, fn in algos.items():
            a = make(kind, 200000)
            tm[f"{name}/{kind}"] = round(timed(lambda: fn(a))[0], 3)
    res["time_200k"] = tm

    # 5. 使うメモリ（n=200000、tracemalloc の peak）
    mem = {}
    for name, fn in algos.items():
        a = make("random", 200000)
        tracemalloc.start()
        fn(a)
        mem[name] = round(tracemalloc.get_traced_memory()[1] / 2**20, 2)
        tracemalloc.stop()
    res["mem_200k_mib"] = mem

    # 6. 最初の要素をピボットにするクイックソート（その場で）を、並んだ入力で
    def naive(a):
        def q(lo, hi):
            if lo >= hi:
                return
            p, i = a[lo], lo
            for j in range(lo + 1, hi + 1):
                if a[j] < p:
                    i += 1
                    a[i], a[j] = a[j], a[i]
            a[lo], a[i] = a[i], a[lo]
            q(lo, i - 1)
            q(i + 1, hi)
        q(0, len(a) - 1)
    nv = {}
    for kind in ("random", "sorted"):
        row = []
        for n in [1000, 2000, 4000]:
            a = wrap(make(kind, n))
            Counted.reset()
            naive(a)
            row.append(Counted.count)
        nv[kind] = row
    res["naive_first_pivot"] = nv
    print("JSON:" + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
