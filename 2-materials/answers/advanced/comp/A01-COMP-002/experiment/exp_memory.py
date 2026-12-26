"""01章02の図のための実験（10分ほど）。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-002/experiment/exp_memory.py
"""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
SRC = ROOT / "1-workspace/01-comp/02-memory/src"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "A01-COMP-001"))
import cache as C  # noqa: E402
import cbench  # noqa: E402
import traces as T  # noqa: E402


def sysctl(name):
    r = subprocess.run(["sysctl", "-n", name], capture_output=True, text=True)
    return r.stdout.strip()


def main():
    tmp = Path(tempfile.mkdtemp())
    out = {k: sysctl(k) for k in ("machdep.cpu.brand_string", "hw.perflevel0.l1dcachesize", "hw.perflevel0.l2cachesize", "hw.cachelinesize", "hw.pagesize")}

    # 1. ポインタをたどる（範囲の大きさ）
    exe = cbench.compile_c(SRC / "chase.c", tmp / "chase", "-O2")
    sizes = sorted({int(2 ** (k / 2)) * 1024 for k in range(4, 39)})   # 4KB〜512MB（√2 倍ずつ）
    out["chase"] = {"bytes": sizes, "random": [], "seq": []}
    for b in sizes:
        out["chase"]["random"].append(cbench.measure(exe, [b], 3)["ns_per_load"])
        out["chase"]["seq"].append(cbench.measure(exe, [b, "seq"], 3)["ns_per_load"])
        print(b // 1024, "KB", out["chase"]["random"][-1], out["chase"]["seq"][-1], flush=True)

    # 2. 表を読む順番
    exe = cbench.compile_c(SRC / "matrix.c", tmp / "matrix", "-O1")
    ns = [256, 384, 500, 512, 768, 1000, 1024, 1500, 2000, 2048, 3000, 4000, 4096]
    out["matrix"] = {"n": ns, "row": [], "col": []}
    for n in ns:
        r = cbench.measure(exe, [n], 3)
        out["matrix"]["row"].append(r["row"])
        out["matrix"]["col"].append(r["col"])
        print("matrix", n, r, flush=True)

    # 3. 作ったキャッシュで見積もる（ways は仮の値）
    rng = np.random.default_rng(0)
    l1_ns = float(np.median([v for b, v in zip(sizes, out["chase"]["random"]) if 16384 <= b <= 65536]))
    l2_ns = float(np.median([v for b, v in zip(sizes, out["chase"]["random"]) if 256 << 10 <= b <= 1 << 20]))
    mem_ns = float(np.median(out["chase"]["random"][-4:]))
    out["levels"] = {"l1": l1_ns, "l2": l2_ns, "mem": mem_ns}
    sim_sizes = [b for b in sizes if b <= 64 << 20]
    out["sim_chase"] = {"bytes": sim_sizes, "ns": []}
    for b in sim_sizes:
        addrs = T.chase(b, 128, rng, rounds=3)
        L1, L2 = C.Cache(131072, 128, 8), C.Cache(16 << 20, 128, 16)
        out["sim_chase"]["ns"].append(T.hierarchy_time([(L1, l1_ns), (L2, l2_ns)], mem_ns, addrs, warmup=len(addrs) // 3))
        print("sim", b // 1024, round(out["sim_chase"]["ns"][-1], 2), flush=True)
    out["sim_matrix"] = {"n": [], "row": [], "col": [], "from_l1": [], "from_l2": [], "from_mem": []}
    for n in (500, 512, 1000, 1024, 2000, 2048):
        out["sim_matrix"]["n"].append(n)
        for order in ("row", "col"):
            L1, L2 = C.Cache(131072, 128, 8), C.Cache(16 << 20, 128, 16)
            t = T.hierarchy_time([(L1, l1_ns), (L2, l2_ns)], mem_ns, T.matrix(n, 8, order))
            out["sim_matrix"][order].append(t)
            if order == "col":
                total = n * n
                out["sim_matrix"]["from_l1"].append(L1.hits / total)
                out["sim_matrix"]["from_l2"].append(L2.hits / total)
                out["sim_matrix"]["from_mem"].append(L2.misses / total)
        print("simm", n, out["sim_matrix"]["row"][-1], out["sim_matrix"]["col"][-1], flush=True)

    # 4. Python（NumPy）でも見えるか：ばらばらの番号で集める
    out["numpy"] = {"bytes": [], "random": [], "sorted": []}
    for k in range(10, 27, 2):
        n = 2 ** k
        a = np.arange(n, dtype=np.int64)
        idx = rng.integers(0, n, 2_000_000)
        sidx = np.sort(idx)
        res = []
        for ix in (idx, sidx):
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                a[ix].sum()
                ts.append((time.perf_counter() - t0) / len(ix) * 1e9)
            res.append(float(np.median(ts)))
        out["numpy"]["bytes"].append(n * 8)
        out["numpy"]["random"].append(res[0])
        out["numpy"]["sorted"].append(res[1])
        print("numpy", n * 8 // 1024, "KB", res, flush=True)

    (HERE / "memory.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
