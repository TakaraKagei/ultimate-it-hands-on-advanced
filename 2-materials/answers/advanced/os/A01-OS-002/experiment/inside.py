"""コンテナの中で動かす実験（exp_memory.py から呼ぶ）。結果を JSON で標準出力に出す。

引数 basic：上限なしのコンテナで動かす部分。oom：--memory=256m のコンテナで動かす部分。
"""

import json
import mmap
import os
import resource
import subprocess
import sys
import time

W = "/tmp/w"
MB = 1024 ** 2


def status():
    out = {}
    for line in open("/proc/self/status"):
        if line.startswith(("VmRSS", "VmSize")):
            k, v = line.split(":")
            out[k] = int(v.split()[0])
    return out


C_SRC = r"""
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
static double now(void){struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec*1e-9;}
int main(void){
  size_t n = 512UL<<20, pg = 4096;
  volatile char *p = mmap(NULL, n, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
  double a = now(); for (size_t i = 0; i < n; i += pg) p[i] = 1;
  double b = now(); for (size_t i = 0; i < n; i += pg) p[i] = 2;
  double c = now();
  printf("%.1f %.1f\n", (b-a)/(n/pg)*1e9, (c-b)/(n/pg)*1e9);
  return 0;
}
"""

PEAK = r"""
import csv, resource, sys
mode, path = sys.argv[1], sys.argv[2]
if mode == "dicts":
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
elif mode == "tuples":
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.reader(f); next(r)
        rows = [(a, b, int(c), int(d), int(e)) for a, b, c, d, e in r]
elif mode == "stream":
    tot = {}
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            tot[r["store"]] = tot.get(r["store"], 0) + int(r["qty"]) * int(r["price"])
elif mode == "array":
    from array import array
    q = array("i"); p = array("i"); s = []
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.reader(f); next(r)
        for row in r:
            q.append(int(row[3])); p.append(int(row[4]))
for line in open("/proc/self/status"):
    if line.startswith("VmHWM"):
        print(int(line.split()[1]))
"""


def basic():
    out = {"page": os.sysconf("SC_PAGE_SIZE"), "overcommit": open("/proc/sys/vm/overcommit_memory").read().strip()}
    for line in open("/proc/meminfo"):
        if line.startswith(("MemTotal", "SwapTotal")):
            k, v = line.split(":")
            out[k] = int(v.split()[0])
    # 10GB を借りて、少しずつさわる
    s0 = status()
    m = mmap.mmap(-1, 10 * 1024 ** 3)
    s1 = status()
    out["map10g"] = {"before": s0, "after": s1}
    curve = []
    f0 = resource.getrusage(resource.RUSAGE_SELF).ru_minflt
    done = 0
    for target in range(0, 201 * MB, 20 * MB):
        for i in range(done, target, 4096):
            m[i] = 1
        done = target
        s = status()
        curve.append({"touched_mb": target / MB, "rss_kb": s["VmRSS"], "vsz_kb": s["VmSize"],
                      "minflt": resource.getrusage(resource.RUSAGE_SELF).ru_minflt - f0})
    out["curve"] = curve
    m.close()
    # C で、はじめてさわる時間と2回目
    open("/tmp/pf.c", "w").write(C_SRC)
    subprocess.run(["gcc", "-O1", "/tmp/pf.c", "-o", "/tmp/pf"], check=True)
    vals = [list(map(float, subprocess.run(["/tmp/pf"], capture_output=True, text=True).stdout.split())) for _ in range(5)]
    out["first_ns"] = min(v[0] for v in vals)
    out["again_ns"] = min(v[1] for v in vals)
    # 読み込み方ごとのいちばん多いときのメモリ
    os.makedirs(W, exist_ok=True)
    subprocess.run([sys.executable, "/repo/1-workspace/02-os/02-memory/tools/make_sales.py", f"{W}/sales.csv", "1000000"],
                   check=True, capture_output=True)
    out["csv_mb"] = os.path.getsize(f"{W}/sales.csv") / 1e6
    open("/tmp/peak.py", "w").write(PEAK)
    out["peak_kb"] = {}
    for mode in ("dicts", "tuples", "array", "stream"):
        r = subprocess.run([sys.executable, "/tmp/peak.py", mode, f"{W}/sales.csv"], capture_output=True, text=True)
        out["peak_kb"][mode] = int(r.stdout.strip()) if r.returncode == 0 else None
    print(json.dumps(out, ensure_ascii=False))


def events():
    return dict(line.split() for line in open("/sys/fs/cgroup/memory.events"))


def oom():
    out = {"memory_max": open("/sys/fs/cgroup/memory.max").read().strip()}
    grab = "import sys\nb=[]\ntry:\n    while True:\n        b.append(bytearray(10*1024**2)); print(len(b)*10, flush=True)\nexcept MemoryError:\n    print('MemoryError', len(b)*10, flush=True)\n"
    open("/tmp/grab.py", "w").write(grab)
    e0 = events()
    r = subprocess.run([sys.executable, "/tmp/grab.py"], capture_output=True, text=True)
    e1 = events()
    out["grab"] = {"returncode": r.returncode, "last": r.stdout.split()[-1], "stderr": r.stderr.strip()[-200:],
                   "oom_kill": int(e1["oom_kill"]) - int(e0["oom_kill"])}
    r = subprocess.run(["sh", "-c", f"ulimit -v 200000; {sys.executable} /tmp/grab.py"], capture_output=True, text=True)
    out["grab_ulimit"] = {"returncode": r.returncode, "last": " ".join(r.stdout.split()[-2:])}
    os.makedirs(W, exist_ok=True)
    subprocess.run([sys.executable, "/repo/1-workspace/02-os/02-memory/tools/make_sales.py", f"{W}/sales.csv", "1000000"],
                   check=True, capture_output=True)
    for name, script in (("load_all", "/repo/1-workspace/02-os/02-memory/review/load_all.py"),
                         ("stream_total", "/repo/2-materials/answers/advanced/os/A01-OS-002/stream_total.py")):
        e0 = events()
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable, script, f"{W}/sales.csv"], capture_output=True, text=True)
        e1 = events()
        out[name] = {"returncode": r.returncode, "stdout": r.stdout.strip()[-200:], "stderr": r.stderr.strip()[-200:],
                     "oom_kill": int(e1["oom_kill"]) - int(e0["oom_kill"]), "time": time.perf_counter() - t0}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    {"basic": basic, "oom": oom}[sys.argv[1]]()
