"""08-06 の実験：Docker Desktop の Linux は VM の中にある。その境目を測る。

    python 08-virt/06-vm/tools/vm_lab.py

使うのは手元の uitho-lab だけ（ダウンロードはしない）。ポートは開けない。
ファイルの実験は、作業フォルダの 08-virt/06-vm/scratch/（あとで消す）と、コンテナの中の /tmp で行う。
"""

import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE.parent
OUT = L / "out"
WS = L.parents[1]

FILES = r'''
import os, sys, time, json
d = sys.argv[1]
os.makedirs(d, exist_ok=True)
t = time.perf_counter()
for i in range(2000):
    with open(f"{d}/f{i}.txt", "w") as f:
        f.write("x" * 100)
w = time.perf_counter() - t
t = time.perf_counter()
n = sum(len(open(f"{d}/f{i}.txt").read()) for i in range(2000))
r = time.perf_counter() - t
t = time.perf_counter()
s = sum(os.stat(f"{d}/f{i}.txt").st_size for i in range(2000))
st = time.perf_counter() - t
t = time.perf_counter()
with open(f"{d}/big.bin", "wb") as f:
    for _ in range(64):
        f.write(b"\0" * (1 << 20))
    f.flush(); os.fsync(f.fileno())
big = time.perf_counter() - t
for i in range(2000):
    os.remove(f"{d}/f{i}.txt")
os.remove(f"{d}/big.bin")
print(json.dumps({"write_2000_ms": round(w * 1000, 1), "read_2000_ms": round(r * 1000, 1),
                  "stat_2000_ms": round(st * 1000, 1), "write_64mb_fsync_ms": round(big * 1000, 1)}))
'''

CPU = r'''
import os, time, json
t = time.perf_counter(); x = 0
for i in range(3_000_000):
    x += i * i
calc = time.perf_counter() - t
t = time.perf_counter()
for _ in range(300_000):
    os.getppid()
sc = time.perf_counter() - t
t = time.perf_counter()
for _ in range(300_000):
    time.time()
tm = time.perf_counter() - t
print(json.dumps({"calc_ms": round(calc * 1000), "getppid_ns": round(sc / 300_000 * 1e9),
                  "time_ns": round(tm / 300_000 * 1e9)}))
'''


def lab(*args, mount=False):
    cmd = ["docker", "run", "--rm"]
    if mount:
        cmd += ["-v", f"{WS}:/work"]
    r = subprocess.run(cmd + ["uitho-lab", *args], capture_output=True, text=True, check=True)
    return r.stdout.strip()


def best(fn, n=3):
    runs = [fn() for _ in range(n)]
    return {k: min(r[k] for r in runs) for k in runs[0]}


def main():
    OUT.mkdir(exist_ok=True)
    res = {}
    info = subprocess.run(["docker", "info", "--format", "{{.NCPU}} {{.MemTotal}} {{.KernelVersion}} {{.Architecture}}"],
                          capture_output=True, text=True).stdout.split()
    host_cpu = int(subprocess.run(["sysctl", "-n", "hw.ncpu"], capture_output=True, text=True).stdout or 0) if sys.platform == "darwin" else None
    host_mem = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout or 0) if sys.platform == "darwin" else None
    vendor = lab("sh", "-c", "cat /sys/class/dmi/id/product_name 2>/dev/null; ls /sys/bus/virtio/devices | wc -l").splitlines()
    res["boundary"] = {"host_os": platform.system(), "host_cpus": host_cpu, "host_mem_gb": round(host_mem / 2**30) if host_mem else None,
                       "vm_cpus": int(info[0]), "vm_mem_gb": round(int(info[1]) / 2**30, 1), "vm_kernel": info[2], "vm_arch": info[3],
                       "dmi_product": vendor[0] if len(vendor) > 1 else "", "virtio_devices": int(vendor[-1])}
    print("files")
    scratch = L / "scratch"
    res["files_inside_vm"] = best(lambda: json.loads(lab("python3", "-c", FILES, "/tmp/uitho")))
    res["files_bind_mount"] = best(lambda: json.loads(lab("python3", "-c", FILES, "/work/08-virt/06-vm/scratch", mount=True)))
    res["files_host_native"] = best(lambda: json.loads(subprocess.run([sys.executable, "-c", FILES, str(scratch)], capture_output=True,
                                                                      text=True, check=True).stdout))
    shutil.rmtree(scratch, ignore_errors=True)
    print("cpu")
    res["cpu_container"] = best(lambda: json.loads(lab("python3", "-c", CPU)))
    res["cpu_host"] = best(lambda: json.loads(subprocess.run([sys.executable, "-c", CPU], capture_output=True, text=True,
                                                             check=True).stdout))
    print("start")
    ts = []
    for _ in range(5):
        t = time.perf_counter()
        subprocess.run(["docker", "run", "--rm", "uitho-lab", "true"], check=True, capture_output=True)
        ts.append(time.perf_counter() - t)
    res["container_start_s"] = round(min(ts), 3)
    (OUT / "vm.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
