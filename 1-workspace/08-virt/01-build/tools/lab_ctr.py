"""08-01 の実験：名前空間・overlayfs・cgroup を、Linux の実験室の中で手で組み立てて測る。

ホストから（Docker Desktop の Linux の中だけで動く。Mac には触れない）：
    python 08-virt/01-build/tools/run_lab.py
run_lab.py は、uitho-lab を --privileged で起動して、このファイルを root で動かす。
結果は out/ctr.json と、チェックが使う out/overlay_upper.json・out/cgroup_samples.json に出す。
"""

import json
import os
import resource
import shutil
import stat
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
CG = Path("/sys/fs/cgroup")
OV = Path("/ov")


def sh(cmd, check=True, **kw):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, **kw)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd}\n{r.stderr}")
    return r


def ns_ids():
    return {n: os.readlink(f"/proc/self/ns/{n}") for n in ("pid", "uts", "net", "mnt", "ipc", "cgroup", "user")}


# ---------------------------------------------------------------- 名前空間
INSIDE = r"""
hostname komorebi-box
echo "hostname=$(hostname)"
echo "pid=$$"
echo "ps=$(ps -e -o pid=,comm= | tr -s ' ' | paste -sd ';')"
echo "links=$(ip -o link | awk -F': ' '{print $2}' | paste -sd ';')"
for n in pid uts net mnt ipc cgroup user; do echo "ns_$n=$(readlink /proc/self/ns/$n)"; done
echo "kernel=$(uname -r)"
"""


def namespaces():
    res = {"outside": {"hostname": sh("hostname").stdout.strip(), "ns": ns_ids(), "kernel": os.uname().release,
                       "procs": int(sh("ps -e --no-headers | wc -l").stdout)}}
    r = subprocess.run(["unshare", "--pid", "--fork", "--mount-proc", "--uts", "--net", "--ipc", "--mount", "sh", "-c", INSIDE],
                       capture_output=True, text=True, check=True)
    inside = dict(line.split("=", 1) for line in r.stdout.strip().splitlines())
    res["inside"] = inside
    res["hostname_after"] = sh("hostname").stdout.strip()
    res["ns_changed"] = sorted(n for n in res["outside"]["ns"] if inside[f"ns_{n}"] != res["outside"]["ns"][n])

    def avg(cmd, n=50):
        t0 = time.perf_counter()
        for _ in range(n):
            subprocess.run(cmd, check=True)
        return round((time.perf_counter() - t0) / n * 1000, 2)

    res["start_ms"] = {"plain": avg(["true"]),
                       "unshare_all": avg(["unshare", "-p", "-f", "-u", "-n", "-i", "-m", "--mount-proc", "true"])}
    # 2つのネットワーク名前空間を veth でつなぐ（docker のブリッジのいちばん小さい形）
    sh("ip netns del uitho-a", check=False)
    sh("ip netns add uitho-a && ip link add uitho-v0 type veth peer name uitho-v1 && ip link set uitho-v1 netns uitho-a"
       " && ip addr add 10.200.0.1/24 dev uitho-v0 && ip link set uitho-v0 up"
       " && ip netns exec uitho-a ip addr add 10.200.0.2/24 dev uitho-v1"
       " && ip netns exec uitho-a ip link set uitho-v1 up && ip netns exec uitho-a ip link set lo up")
    before = sh("ip netns exec uitho-a ip -o link").stdout.count("\n")
    p = sh("ping -c 5 -i 0.2 -q 10.200.0.2").stdout
    res["veth"] = {"links_in_ns": before, "ping": p.strip().splitlines()[-1],
                   "routes_in_ns": sh("ip netns exec uitho-a ip route").stdout.strip()}
    sh("ip netns del uitho-a", check=False)
    sh("ip link del uitho-v0", check=False)
    return res


# ---------------------------------------------------------------- overlayfs
def kind(p):
    st = os.lstat(p)
    if stat.S_ISCHR(st.st_mode):
        return f"char {os.major(st.st_rdev)},{os.minor(st.st_rdev)}"
    if stat.S_ISDIR(st.st_mode):
        try:
            if os.getxattr(p, "trusted.overlay.opaque") == b"y":
                return "dir opaque"
        except OSError:
            pass
        return "dir"
    return "file"


def tree(root):
    out = {}
    for dirpath, dirs, files in os.walk(root):
        for name in sorted(dirs + files):
            p = Path(dirpath) / name
            rel = str(p.relative_to(root))
            k = kind(p)
            out[rel] = k if k != "file" else ("file " + p.read_text(errors="replace").strip()[:40] if p.stat().st_size < 1000
                                               else f"file {p.stat().st_size} bytes")
    return dict(sorted(out.items()))


def overlay():
    sh(f"umount -R {OV}", check=False)
    OV.mkdir(exist_ok=True)
    sh(f"mount -t tmpfs -o size=600m tmpfs {OV}")
    for d in ("base", "app", "up1", "work1", "c1", "up2", "work2", "c2"):
        (OV / d).mkdir()
    # 下の層 base：OS とメニュー
    (OV / "base/etc").mkdir()
    (OV / "base/etc/menu.txt").write_text("blend 450\n")
    (OV / "base/etc/hours.txt").write_text("8:00-20:00\n")
    (OV / "base/data").mkdir()
    (OV / "base/data/photos.bin").write_bytes(os.urandom(64 * 1024 * 1024))
    (OV / "base/logs").mkdir()
    (OV / "base/logs/old1.log").write_text("old\n")
    (OV / "base/logs/old2.log").write_text("old\n")
    # 上の層 app：値上げしたメニュー
    (OV / "app/etc").mkdir()
    (OV / "app/etc/menu.txt").write_text("blend 480\n")
    (OV / "app/app.py").write_text("print('hello')\n")
    opts = lambda n: f"lowerdir={OV}/app:{OV}/base,upperdir={OV}/up{n},workdir={OV}/work{n}"  # noqa: E731
    sh(f"mount -t overlay overlay -o {opts(1)} {OV}/c1 && mount -t overlay overlay -o {opts(2)} {OV}/c2")
    c1 = OV / "c1"
    res = {"menu_seen": (c1 / "etc/menu.txt").read_text().strip()}
    with open(c1 / "etc/hours.txt", "a") as f:
        f.write("sun closed\n")
    t0 = time.perf_counter()
    with open(c1 / "data/photos.bin", "r+b") as f:
        f.write(b"X")
    first = time.perf_counter() - t0
    t0 = time.perf_counter()
    with open(c1 / "data/photos.bin", "r+b") as f:
        f.seek(10)
        f.write(b"Y")
    second = time.perf_counter() - t0
    res["copy_up_ms"] = {"first_write_64mb": round(first * 1000, 1), "second_write": round(second * 1000, 3)}
    (c1 / "etc/menu.txt").unlink()
    shutil.rmtree(c1 / "logs")
    (c1 / "logs").mkdir()
    (c1 / "logs/today.log").write_text("new\n")
    (c1 / "notes.txt").write_text("c1 only\n")
    res["merged_c1"] = tree(c1)
    res["upper_c1"] = tree(OV / "up1")
    res["merged_c2"] = tree(OV / "c2")
    res["lower_untouched"] = tree(OV / "base") == {**{k: v for k, v in tree(OV / "base").items()}} and \
        (OV / "base/etc/menu.txt").read_text() == "blend 450\n"
    res["sizes_mb"] = {d: round(int(sh(f"du -sm {OV}/{d}").stdout.split()[0]), 1) for d in ("base", "app", "up1", "up2")}
    sh(f"umount {OV}/c1 {OV}/c2 && umount {OV}")
    return res


# ---------------------------------------------------------------- cgroup v2
def cgw(path, name, value):
    (path / name).write_text(value)


def kv(text):
    return {a: int(b) for a, b in (line.split() for line in text.strip().splitlines())}


def run_in(cg, argv, timeout=60):
    """cg の中で argv を動かす（子が exec の前に自分を cg に入れる）。"""
    def enter():
        (cg / "cgroup.procs").write_text(str(os.getpid()))
    t0 = time.perf_counter()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    p = subprocess.run(argv, preexec_fn=enter, capture_output=True, text=True, timeout=timeout)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    return p, round(time.perf_counter() - t0, 2), round((after.ru_utime + after.ru_stime) - (before.ru_utime + before.ru_stime), 2)


def cgroups():
    res = {"controllers": (CG / "cgroup.controllers").read_text().split()}
    try:
        cgw(CG, "cgroup.subtree_control", "+memory +cpu +pids")
        res["enable_at_root"] = "できた"
    except OSError as e:
        res["enable_at_root"] = f"{type(e).__name__}: {e.strerror}"
    init = CG / "init"
    init.mkdir(exist_ok=True)
    for pid in (CG / "cgroup.procs").read_text().split():
        try:
            cgw(init, "cgroup.procs", pid)
        except OSError:
            pass
    cgw(CG, "cgroup.subtree_control", "+memory +cpu +pids")
    res["enable_after_moving"] = (CG / "cgroup.subtree_control").read_text().split()

    # メモリ
    m = CG / "uitho-mem"
    m.mkdir(exist_ok=True)
    cgw(m, "memory.max", str(64 * 1024 * 1024))
    if (m / "memory.swap.max").exists():
        cgw(m, "memory.swap.max", "0")
    alloc = "import sys\nb=[]\nfor i in range(1, 21):\n    b.append(bytearray(16*1024*1024))\n    print(i*16, flush=True)\n"
    p, sec, _ = run_in(m, ["python3", "-c", alloc])
    res["memory"] = {"limit_mb": 64, "last_printed_mb": int(p.stdout.split()[-1]) if p.stdout.split() else 0,
                     "returncode": p.returncode, "events": kv((m / "memory.events").read_text()),
                     "peak_mb": round(int((m / "memory.peak").read_text()) / 1024 / 1024, 1) if (m / "memory.peak").exists() else None,
                     "meminfo_total_mb_inside": None}
    p, _, _ = run_in(m, ["sh", "-c", "grep MemTotal /proc/meminfo"])
    res["memory"]["meminfo_total_mb_inside"] = round(int(p.stdout.split()[1]) / 1024)

    # CPU
    c = CG / "uitho-cpu"
    c.mkdir(exist_ok=True)
    busy = "import time\nt=time.time()\nwhile time.time()-t<2: pass\n"
    samples = {}
    for label, quota in (("max", "max 100000"), ("20pct", "20000 100000"), ("50pct_2procs", "50000 100000")):
        cgw(c, "cpu.max", quota)
        before = (c / "cpu.stat").read_text()
        code = busy if label != "50pct_2procs" else (
            "import os,time\nkids=[]\nfor _ in range(2):\n    pid=os.fork()\n    if pid==0:\n        t=time.time()\n"
            "        while time.time()-t<2: pass\n        os._exit(0)\n    kids.append(pid)\nfor k in kids: os.waitpid(k,0)\n")
        argv = ["python3", "-c", code]
        p, wall, cpu = run_in(c, argv)
        after = (c / "cpu.stat").read_text()
        samples[label] = {"cpu_max": quota, "wall_sec": wall, "cpu_sec": cpu, "before": before, "after": after,
                          "returncode": p.returncode, "stderr": p.stderr[-200:]}
    res["cpu"] = {k: {x: v[x] for x in ("cpu_max", "wall_sec", "cpu_sec")} for k, v in samples.items()}

    # pids
    pc = CG / "uitho-pids"
    pc.mkdir(exist_ok=True)
    cgw(pc, "pids.max", "16")
    fork = ("import os,time\nok=0\nkids=[]\nfor i in range(50):\n    try:\n        pid=os.fork()\n    except OSError as e:\n"
            "        print('fail', i, e.errno, flush=True); break\n    if pid==0:\n        time.sleep(1); os._exit(0)\n"
            "    kids.append(pid)\nprint('forked', len(kids))\nfor k in kids: os.waitpid(k,0)\n")
    p, _, _ = run_in(pc, ["python3", "-c", fork])
    res["pids"] = {"max": 16, "out": p.stdout.strip().splitlines(), "events": kv((pc / "pids.events").read_text())}
    for d in (m, c, pc):
        d.rmdir()
    return res, samples


def main():
    OUT.mkdir(exist_ok=True)
    res = {}
    print("名前空間…")
    res["ns"] = namespaces()
    print("overlayfs…")
    res["overlay"] = overlay()
    print("cgroup…")
    res["cgroup"], samples = cgroups()
    (OUT / "ctr.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    (OUT / "overlay_upper.json").write_text(json.dumps({"merged_c1": res["overlay"]["merged_c1"],
                                                         "upper_c1": res["overlay"]["upper_c1"],
                                                         "merged_c2": res["overlay"]["merged_c2"]}, ensure_ascii=False, indent=1) + "\n")
    (OUT / "cgroup_samples.json").write_text(json.dumps(samples, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
