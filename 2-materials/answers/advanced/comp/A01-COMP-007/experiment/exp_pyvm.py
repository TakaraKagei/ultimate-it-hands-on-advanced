"""01章07の図のための実験（1〜2分）。

    .venv/bin/python 2-materials/answers/advanced/comp/A01-COMP-007/experiment/exp_pyvm.py
"""

import dis
import json
import subprocess
import sys
import tempfile
import timeit
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import compiler as C  # noqa: E402
import minivm as V  # noqa: E402

N = 200_000

SRC = """s = 0
i = 0
while i < len(p):
    s += p[i] * q[i]
    i += 1
return s"""


def total(p, q):
    s = 0
    i = 0
    while i < len(p):
        s += p[i] * q[i]
        i += 1
    return s


def total_for(p, q):
    s = 0
    for i in range(len(p)):
        s += p[i] * q[i]
    return s


def total_zip(p, q):
    s = 0
    for a, b in zip(p, q):
        s += a * b
    return s


def total_map(p, q):
    import operator
    return sum(map(operator.mul, p, q))


def count_opcodes(f, *args):
    n = 0

    def tr(frame, ev, arg):
        nonlocal n
        if frame.f_code is f.__code__:
            frame.f_trace_opcodes = True
            if ev == "opcode":
                n += 1
            return tr
        return None
    sys.settrace(tr)
    f(*args)
    sys.settrace(None)
    return n


def best(fn, rep=5):
    return min(timeit.repeat(fn, number=1, repeat=rep))


C_SRC = r"""
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int main(int argc, char **argv) {
  long n = atol(argv[1]);
  long *p = malloc(n * sizeof(long)), *q = malloc(n * sizeof(long));
  for (long i = 0; i < n; i++) { p[i] = i; q[i] = 2; }
  double bestt = 1e9; volatile long sink = 0;
  for (int r = 0; r < 20; r++) {
    struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a);
    long s = 0;
    for (long i = 0; i < n; i++) { s += p[i] * q[i]; __asm__ volatile("" : "+r"(s)); }
    clock_gettime(CLOCK_MONOTONIC, &b);
    double t = (b.tv_sec - a.tv_sec) + (b.tv_nsec - a.tv_nsec) * 1e-9;
    if (t < bestt) bestt = t; sink += s;
  }
  printf("%.4f\n", bestt / n * 1e9);
  return 0;
}
"""


def c_time():
    with tempfile.TemporaryDirectory() as d:
        src = Path(d, "dot.c")
        src.write_text(C_SRC)
        exe = Path(d, "dot")
        subprocess.run(["cc", "-O1", str(src), "-o", str(exe)], check=True)
        return float(subprocess.run([str(exe), str(N)], capture_output=True, text=True, check=True).stdout)


def main():
    p = list(range(N))
    q = [2] * N
    out = {}
    code = C.compile_src(SRC)
    res, steps = V.run(code, {"p": p, "q": q})
    assert res == total(p, q)
    ops = count_opcodes(total, p[:1000], q[:1000])
    out["ops_per_iter_cpython"] = ops / 1000
    out["ops_per_iter_vm"] = steps / N
    t_py = best(lambda: total(p, q))
    t_vm = best(lambda: V.run(code, {"p": p, "q": q}), rep=3)
    a = np.array(p)
    b = np.array(q)
    t_np = best(lambda: int(a @ b), rep=20)
    out["ns_per_iter"] = {"C (-O1)": c_time(), "NumPy": t_np / N * 1e9, "Python": t_py / N * 1e9, "minivm": t_vm / N * 1e9}
    out["ns_per_op"] = {"cpython": t_py / N * 1e9 / out["ops_per_iter_cpython"], "minivm": t_vm / N * 1e9 / out["ops_per_iter_vm"]}
    print(out, flush=True)
    out["variants"] = []
    for name, f in (("while と添字", total), ("for と range", total_for), ("for と zip", total_zip), ("sum と map", total_map)):
        n_ops = count_opcodes(f, p[:1000], q[:1000]) / 1000
        out["variants"].append({"name": name, "ops": n_ops, "ns": best(lambda f=f: f(p, q)) / N * 1e9})
    print(out["variants"], flush=True)
    # 型による特化
    pf = [float(x) for x in p]
    pm = [float(x) if x % 2 else x for x in p]
    for _ in range(3):
        total(p[:1000], q[:1000])
    spec = {}
    for name, pp in (("int", p), ("float", pf), ("mixed", pm)):
        def f(pp=pp):
            return total(pp, q)
        t = best(f)
        spec[name] = t / N * 1e9
    out["types_ns"] = spec

    def specialized(data):
        ns = {}
        exec(compile("def g(p, q):\n s = 0\n i = 0\n while i < len(p):\n  s += p[i] * q[i]\n  i += 1\n return s\n", "<g>", "exec"), ns)
        g = ns["g"]
        for _ in range(20):
            g(data[:2000], q[:2000])
        return sorted({i.opname for i in dis.get_instructions(g, adaptive=True) if i.opname.startswith(("BINARY_OP", "COMPARE_OP"))})
    out["specialized"] = {"int": specialized(p), "float": specialized(pf), "mixed": specialized(pm)}
    print(out["types_ns"], out["specialized"])
    # 定数のたたみこみ
    out["fold_cpython"] = [(i.opname, i.argrepr) for i in dis.get_instructions(compile("x = 60 * 60 * 24", "<s>", "exec"))]
    out["sizes"] = {"int": sys.getsizeof(1), "float": sys.getsizeof(1.5), "list_1000": sys.getsizeof([0] * 1000),
                    "ndarray_1000": int(np.zeros(1000, dtype=np.int64).nbytes)}
    out["version"] = sys.version.split()[0]
    (HERE / "pyvm.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(out["fold_cpython"], out["sizes"])


if __name__ == "__main__":
    main()
