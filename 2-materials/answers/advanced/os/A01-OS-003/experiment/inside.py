"""コンテナの中で動かす実験（exp_fileio.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import os
import random
import signal
import subprocess
import sys
import time

W = "/tmp/w"
SOL = "/repo/2-materials/answers/advanced/os/A01-OS-003"
REVIEW = "/repo/1-workspace/02-os/03-fileio/review"
MB = 1024 ** 2
REC = (json.dumps({"id": 1, "items": [101, 202, 301], "total": 1520}) + "\n").encode()


def dirty_kb():
    for line in open("/proc/meminfo"):
        if line.startswith("Dirty:"):
            return int(line.split()[1])


def bench(mode, n=2000):
    p = f"{W}/log.jsonl"
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_APPEND, 0o644)
    t = time.perf_counter()
    for i in range(n):
        os.write(fd, REC)
        if mode == "fsync":
            os.fsync(fd)
        elif mode == "fdatasync":
            os.fdatasync(fd)
        elif mode == "every10" and i % 10 == 9:
            os.fsync(fd)
        elif mode == "every100" and i % 100 == 99:
            os.fsync(fd)
    if mode != "none":
        os.fsync(fd)
    dt = time.perf_counter() - t
    os.close(fd)
    return dt / n * 1e6


def readall(p):
    fd = os.open(p, os.O_RDONLY)
    t = time.perf_counter()
    while os.read(fd, MB):
        pass
    dt = time.perf_counter() - t
    os.close(fd)
    return dt


def evict(p):
    fd = os.open(p, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(fd)


NAIVE_LOOP = r"""
import json, sys
sys.path.insert(0, "%s")
import save_orders as S
orders = S.load(sys.argv[1])
while True:
    orders.append({"id": len(orders) + 1, "items": [101, 202, 301], "total": 1520, "note": "テイクアウト" * 5})
    S.save(sys.argv[1], orders)
""" % REVIEW

ATOMIC_LOOP = r"""
import json, sys
sys.path.insert(0, "%s")
import durable as D
orders = json.load(open(sys.argv[1], encoding="utf-8"))
while True:
    orders.append({"id": len(orders) + 1, "items": [101, 202, 301], "total": 1520, "note": "テイクアウト" * 5})
    D.atomic_write(sys.argv[1], json.dumps(orders, ensure_ascii=False).encode("utf-8"))
""" % SOL

APPEND_LOOP = r"""
import sys
sys.path.insert(0, "%s")
import durable as D
i = 0
while True:
    i += 1
    D.append_record(sys.argv[1], {"id": i, "items": [101, 202, 301], "total": 1520, "note": "テイクアウト" * 5})
""" % SOL


def crash_trials(kind, trials, rng):
    script = {"naive": NAIVE_LOOP, "atomic": ATOMIC_LOOP, "append": APPEND_LOOP}[kind]
    open(f"{W}/loop_{kind}.py", "w").write(script)
    res = {"ok": 0, "empty": 0, "broken": 0, "torn_tail": 0}
    seed = [{"id": i + 1, "items": [101, 202, 301], "total": 1520, "note": "テイクアウト" * 5} for i in range(3000)]
    for _ in range(trials):
        p = f"{W}/orders_{kind}.json"
        for f in os.listdir(W):
            if f.startswith(f".orders_{kind}"):
                os.unlink(f"{W}/{f}")
        if kind == "append":
            if os.path.exists(p):
                os.unlink(p)
        else:
            open(p, "w").write(json.dumps(seed, ensure_ascii=False))
        proc = subprocess.Popen([sys.executable, f"{W}/loop_{kind}.py", p])
        time.sleep(rng.uniform(0.3, 0.8))
        proc.send_signal(signal.SIGKILL)
        proc.wait()
        raw = open(p, "rb").read() if os.path.exists(p) else b""
        if kind == "append":
            sys.path.insert(0, SOL)
            import durable as D
            recs, dropped = D.read_records(p)
            res["torn_tail"] += dropped
            res["ok"] += 1 if recs else 0
            continue
        if not raw:
            res["empty"] += 1
            continue
        try:
            json.loads(raw)
            res["ok"] += 1
        except ValueError:
            res["broken"] += 1
    return res


def save_speed(n=1000):
    """注文を n 件、1件ずつ保存する時間（3つのやり方）。"""
    out = {}
    sys.path.insert(0, SOL)
    sys.path.insert(0, REVIEW)
    import durable as D
    import save_orders as S
    rec = {"id": 0, "items": [101, 202, 301], "total": 1520, "note": "テイクアウト" * 5}
    for kind in ("naive", "atomic", "append"):
        p = f"{W}/speed_{kind}"
        if os.path.exists(p):
            os.unlink(p)
        orders = []
        t = time.perf_counter()
        for i in range(n):
            orders.append(dict(rec, id=i + 1))
            if kind == "naive":
                S.save(p, orders)
            elif kind == "atomic":
                D.atomic_write(p, json.dumps(orders, ensure_ascii=False).encode("utf-8"))
            else:
                D.append_record(p, orders[-1])
        out[kind] = {"seconds": time.perf_counter() - t, "bytes": os.path.getsize(p)}
    return out


def main():
    os.makedirs(W, exist_ok=True)
    out = {"fs": subprocess.run(["sh", "-c", "df -T /tmp | tail -1 | awk '{print $2}'"], capture_output=True, text=True).stdout.strip()}
    out["us_per_record"] = {m: min(bench(m) for _ in range(3)) for m in ("none", "every100", "every10", "fdatasync", "fsync")}
    # ページキャッシュ
    p = f"{W}/big.bin"
    blk = os.urandom(MB)
    d0 = dirty_kb()
    t = time.perf_counter()
    with open(p, "wb") as f:
        for _ in range(256):
            f.write(blk)
        f.flush()
        t_write = time.perf_counter() - t
        d1 = dirty_kb()
        t = time.perf_counter()
        os.fsync(f.fileno())
        t_fsync = time.perf_counter() - t
        d2 = dirty_kb()
    out["write256"] = {"write_s": t_write, "fsync_s": t_fsync, "dirty_kb": [d0, d1, d2]}
    cold, warm = [], []
    for _ in range(3):
        evict(p)
        cold.append(readall(p))
        warm.append(readall(p))
    out["read256"] = {"cold_s": min(cold), "warm_s": min(warm)}
    os.unlink(p)
    out["save_speed"] = save_speed()
    rng = random.Random(7)
    out["crash"] = {k: crash_trials(k, 40, rng) for k in ("naive", "atomic", "append")}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
