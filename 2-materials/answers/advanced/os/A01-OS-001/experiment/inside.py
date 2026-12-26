"""コンテナの中で動かす実験（exp_syscall.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import os
import re
import subprocess
import sys
import time

W = "/tmp/w"
N = 20000


def run(cmd, strace=False):
    if strace:
        out = subprocess.run(["strace", "-f", "-c", "-o", "/tmp/c.txt"] + cmd, capture_output=True, text=True, cwd=W)
        txt = open("/tmp/c.txt").read()
        rows = {}
        for line in txt.splitlines():
            m = re.match(r"\s*[\d.]+\s+[\d.]+\s+\d+\s+(\d+)\s+(\d*)\s*(\w+)$", line)
            if m and m.group(3) != "total":
                rows[m.group(3)] = {"calls": int(m.group(1)), "errors": int(m.group(2) or 0)}
        tot = re.search(r"\s(\d+)\s+(\d*)\s*total", txt)
        return {"syscalls": int(tot.group(1)), "errors": int(tot.group(2) or 0), "rows": rows}
    best = 1e9
    for _ in range(5):
        t0 = time.perf_counter()
        subprocess.run(cmd, capture_output=True, cwd=W, check=True)
        best = min(best, time.perf_counter() - t0)
    return best


VARIANTS = {
    "山田さんのまま": "review/aggregate.py",
    "設定を1回だけ読む": "v1.py",
    "＋ ログを最後にまとめて書く": "v2.py",
    "＋ ファイルを json.load で読む（直したもの）": "aggregate_fixed.py",
}


def make_variants():
    src = open(f"{W}/review/aggregate.py", encoding="utf-8").read()
    v1 = src.replace("    for name in sorted(os.listdir(folder)):\n        prices = load_prices()",
                     "    prices = load_prices()\n    for name in sorted(os.listdir(folder)):")
    assert v1 != src
    v2 = v1.replace('        log(f"{name} {amount}")', '        lines.append(f"{name} {amount}\\n")')
    v2 = v2.replace("    by_store = {}\n", "    by_store = {}\n    lines = []\n", 1)
    v2 = v2.replace('    print(f"合計', '    with open("aggregate.log", "a", encoding="utf-8") as f:\n        f.writelines(lines)\n    print(f"合計', 1)
    assert v2 != v1
    for name, text in (("v1.py", v1), ("v2.py", v2)):
        with open(f"{W}/{name}", "w", encoding="utf-8") as f:
            f.write(text.replace('os.path.join(os.path.dirname(__file__), "..", "tools"', 'os.path.join(os.path.dirname(__file__), "tools"'))


WRITE_SRC = r'''
import os, sys, time
mode = sys.argv[1]; n = 100000
line = "2026-12-25 09:00:00 駅前店 レシート 520円\n"
t0 = time.perf_counter()
if mode == "buffered":
    with open("/tmp/out.log", "w", encoding="utf-8") as f:
        for i in range(n): f.write(line)
elif mode == "flush":
    with open("/tmp/out.log", "w", encoding="utf-8") as f:
        for i in range(n): f.write(line); f.flush()
elif mode == "reopen":
    for i in range(n):
        with open("/tmp/out.log", "a", encoding="utf-8") as f: f.write(line)
print(time.perf_counter() - t0)
'''

C_SRC = r'''
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
static double now(void){struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec*1e-9;}
volatile long sink;
__attribute__((noinline)) long f(long x){ __asm__ volatile(""); return x + 1; }
int main(void){ long n=5000000; double a=now(); for(long i=0;i<n;i++) sink += syscall(SYS_getppid);
 double b=now(); for(long i=0;i<n;i++){ sink += f(i); __asm__ volatile(""); } double c=now();
 printf("%.2f %.2f\n",(b-a)/n*1e9,(c-b)/n*1e9); return 0; }
'''


def main():
    os.chdir(W)
    subprocess.run([sys.executable, "tools/make_receipts.py", "data/receipts", str(N)], check=True, capture_output=True)
    make_variants()
    out = {"n": N, "variants": []}
    for name, script in VARIANTS.items():
        r = run([sys.executable, script, "data/receipts"], strace=True)
        t = run([sys.executable, script, "data/receipts"])
        out["variants"].append({"name": name, "time": t, "syscalls": r["syscalls"], "rows": r["rows"]})
        print(name, t, r["syscalls"], file=sys.stderr)
    t0 = time.perf_counter()
    subprocess.run(["strace", "-f", "-o", "/dev/null", sys.executable, "review/aggregate.py", "data/receipts"], capture_output=True, check=True)
    out["strace_time_buggy"] = time.perf_counter() - t0
    # 書き込み
    open("/tmp/wr.py", "w", encoding="utf-8").write(WRITE_SRC)
    out["writes"] = []
    for mode in ("buffered", "flush", "reopen"):
        t = min(float(subprocess.run([sys.executable, "/tmp/wr.py", mode], capture_output=True, text=True, check=True).stdout) for _ in range(3))
        r = run([sys.executable, "/tmp/wr.py", mode], strace=True)
        out["writes"].append({"mode": mode, "time": t, "syscalls": r["syscalls"],
                              "write": r["rows"].get("write", {}).get("calls", 0)})
        print(mode, t, r["syscalls"], file=sys.stderr)
    # 1回のシステムコール
    open("/tmp/sc.c", "w").write(C_SRC)
    subprocess.run(["gcc", "-O1", "/tmp/sc.c", "-o", "/tmp/sc"], check=True)
    sc, fn = map(float, subprocess.run(["/tmp/sc"], capture_output=True, text=True, check=True).stdout.split())
    out["c_syscall_ns"] = sc
    out["c_call_ns"] = fn
    # Python の起動
    r = run([sys.executable, "-c", "pass"], strace=True)
    out["startup"] = {"syscalls": r["syscalls"], "errors": r["errors"], "openat": r["rows"].get("openat", {})}
    out["kernel"] = os.uname().release
    out["ncpu"] = os.cpu_count()
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
