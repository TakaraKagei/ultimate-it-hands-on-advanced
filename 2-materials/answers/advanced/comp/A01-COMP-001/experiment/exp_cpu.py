"""01章01の図のための実験（数分）。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-001/experiment/exp_cpu.py
"""

import json
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
SRC = ROOT / "1-workspace/01-comp/01-cpu/src"
sys.path.insert(0, str(HERE.parent))
import cbench  # noqa: E402
import predictor as P  # noqa: E402


def python_branch(v):
    s = 0
    for x in v:
        if x >= 128:
            s += x
    return s


def main():
    tmp = Path(tempfile.mkdtemp())
    out = {"machine": platform.machine(), "cc": subprocess.run(["cc", "--version"], capture_output=True, text=True).stdout.splitlines()[0]}
    try:
        out["cpu"] = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    except OSError:
        out["cpu"] = ""
    n = 100000

    # 1. 並べた数と、ばらばらの数（最適化の段階ごと）
    out["branch"] = {}
    for opt in ("-O0", "-O1", "-O2"):
        exe = cbench.compile_c(SRC / "branch.c", tmp / f"branch{opt}", opt)
        out["branch"][opt] = {k: cbench.measure(exe, [k, n], 5) for k in ("sorted", "random")}
    print("branch", json.dumps(out["branch"]), flush=True)

    # 2. 型の長さ
    exe = tmp / "branch-O1"
    periods = [2 ** i for i in range(1, 17)]
    out["period"] = {"P": periods, "branchy": [], "plain": []}
    for p in periods:
        r = cbench.measure(exe, ["period", p, max(n, 4 * p)], 5)
        out["period"]["branchy"].append(r["branchy"])
        out["period"]["plain"].append(r["plain"])
    print("period", [round(x, 2) for x in out["period"]["branchy"]], flush=True)
    sim = {}
    for k in (4, 8, 12, 16, 20):
        sim[str(k)] = [P.miss_rate(P.History(k), P.pattern(p, 8 * max(p, 4096), np.random.default_rng(p)), warmup=4 * max(p, 4096)) for p in periods]
    out["sim"] = sim
    print("sim", {k: [round(x, 2) for x in v] for k, v in sim.items()}, flush=True)

    # 3. 足す先の数
    out["chain"] = {}
    for opt, extra in (("-O1", ()), ("-O2", ()), ("-O2", ("-ffast-math",))):
        exe = cbench.compile_c(SRC / "chain.c", tmp / f"chain{opt}{len(extra)}", opt, extra)
        out["chain"][opt + (" -ffast-math" if extra else "")] = cbench.measure(exe, [n], 5)
    print("chain", out["chain"], flush=True)

    # 4. Python で同じこと
    rng = np.random.default_rng(42)
    v = rng.integers(0, 256, n).tolist()
    vs = sorted(v)
    res = {}
    for name, data in (("sorted", vs), ("random", v)):
        ts = []
        for _ in range(5):
            t0 = time.perf_counter()
            python_branch(data)
            ts.append((time.perf_counter() - t0) / n * 1e9)
        res[name] = float(np.median(ts))
    out["python"] = res
    print("python", res, flush=True)
    (HERE / "cpu.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
