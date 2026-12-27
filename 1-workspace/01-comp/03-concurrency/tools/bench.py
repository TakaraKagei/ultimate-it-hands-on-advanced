"""自分の pools.py・shared.py で、並行と並列を測る。

    python 01-comp/03-concurrency/tools/bench.py           # 今の Python で
    python 01-comp/03-concurrency/tools/bench.py --both    # GIL のある Python と、フリースレッド版（3.14t）の両方で
"""

import json
import os
import platform
import subprocess
import sys
import sysconfig
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import pools as P   # noqa: E402
import shared as S  # noqa: E402
from tools.stores import STORES, afetch, crunch, fetch  # noqa: E402


def crunch_task(store):
    return crunch(store)


def measure():
    gil = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
    out = {"python": platform.python_version(), "free_threading_build": bool(sysconfig.get_config_var("Py_GIL_DISABLED")),
           "gil": gil, "cpus": os.cpu_count()}
    io = {}
    io["serial"], _ = P.timed(P.run_serial, fetch, STORES)
    io["threads_16"], _ = P.timed(P.run_threads, fetch, STORES, 16)
    io["async_20"], _ = P.timed(P.run_async, afetch, STORES, 20)
    out["io"] = io
    jobs = list(range(1, 9))
    def best(*args):
        runs = [P.timed(*args) for _ in range(3)]
        return min(t for t, _ in runs), runs[0][1]
    cpu = {}
    cpu["serial"], ref = best(P.run_serial, crunch_task, jobs)
    cpu["threads_8"], r1 = best(P.run_threads, crunch_task, jobs, 8)
    cpu["processes_8"], r2 = best(P.run_processes, crunch_task, jobs, 8)
    assert r1 == ref == r2
    out["cpu"] = cpu
    scale = {}
    jobs8 = list(range(1, 9))
    base = best(P.run_serial, crunch_task, jobs8)[0]
    for n in (1, 2, 4, 6, 8):
        fn = P.run_processes if gil else P.run_threads
        scale[n] = round(base / best(fn, crunch_task, jobs8, n)[0], 2)
    out["scaling"] = {"way": "processes" if gil else "threads", "serial": round(base, 3), "speedup": scale}
    out["race"] = {"expected": 8 * 200_000, "unsafe": S.count_unsafe(8, 200_000),
                   "locked": S.count_locked(8, 200_000), "local": S.count_local(8, 200_000)}
    out["race_time"] = {k: round(best(f, 8, 200_000)[0], 3) for k, f in
                        (("unsafe", S.count_unsafe), ("locked", S.count_locked), ("local", S.count_local))}
    return out


def show(r):
    kind = "フリースレッド版（GIL なし）" if not r["gil"] else "GIL のある Python"
    print(f"\n■ Python {r['python']}：{kind}、CPU {r['cpus']} 個")
    print("  店 40 軒に売上を聞く（待つ仕事）：" + "、".join(f"{k} {v:.2f} 秒" for k, v in r["io"].items()))
    print("  明細を 8 つ集計する（CPU の仕事、3 回の最小）：" + "、".join(f"{k} {v:.2f} 秒" for k, v in r["cpu"].items()))
    sc = r["scaling"]
    print(f"  並べる数ごとの速さ（{sc['way']}、順に動かすのを 1 とする）：" + "、".join(f"{n} つ {v} 倍" for n, v in sc["speedup"].items()))
    rc = r["race"]
    print(f"  8 スレッドで 20 万回ずつ数える（正しくは {rc['expected']:,}）：鍵なし {rc['unsafe']:,}、鍵あり {rc['locked']:,}、自分の分を足す {rc['local']:,}")
    print("    かかった秒：" + "、".join(f"{k} {v} 秒" for k, v in r["race_time"].items()))


if __name__ == "__main__":
    if "--json" in sys.argv:
        print(json.dumps(measure()))
    elif "--both" in sys.argv:
        ft = os.environ.get("UITHO_PY_FT") or subprocess.run(["uv", "python", "find", "3.14t"], capture_output=True, text=True).stdout.strip()
        results = []
        for py in (sys.executable, ft):
            if not py:
                print("フリースレッド版が見つかりません。uv python install 3.14t で入れてください")
                continue
            res = subprocess.run([py, __file__, "--json"], capture_output=True, text=True, check=True)
            results.append(json.loads(res.stdout))
            show(results[-1])
        (L / "out").mkdir(exist_ok=True)
        (L / "out" / "bench.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
    else:
        show(measure())
