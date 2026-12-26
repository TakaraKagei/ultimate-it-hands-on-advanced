"""07-09 の実験：自分で作った wal.py と lsm.py を測る（07-db/09-storage で動かす）。

    python 07-db/09-storage/tools/bench.py           # 2〜3分
    python 07-db/09-storage/tools/bench.py --pg      # uitho-pg で synchronous_commit も比べる（pg.py start が要る）

1. fsync の仕方で、1秒に何件書けるか（always / F_FULLFSYNC（macOS）/ 100件ごと / never）
2. 書いている最中に kill -9 しても、「書けた」と返した分は残るか
3. 書きかけで切れたファイル（ランダムな位置で切る）から、どこまで戻るか
4. LSM：10万件を書く。SSTable の数・書いたバイト数（書きこみの増幅）・ないキーを探すときに読む SSTable の数
5. 比べる相手：SQLite（B木）に同じ10万件
結果は画面と out/storage.json に出す。作業用のファイルは data/ に作り、最後に消す。
"""

import json
import os
import random
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LESSON = HERE.parent
sys.path.insert(0, str(LESSON))
import lsm as L  # noqa: E402
import wal as W  # noqa: E402

DATA = LESSON / "data"


def fresh(name):
    p = DATA / name
    if p.exists():
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    return p


def fsync_modes(n=1500):
    out = {}
    for mode in ("always", "fullfsync", "batch100", "never"):
        p = fresh(f"fsync-{mode}.log")
        log = W.WAL(p, sync="batch" if mode != "always" else "always")
        t0 = time.perf_counter()
        for i in range(n):
            log.append(W.PUT, f"k{i}".encode(), b"x" * 100)
            if mode == "fullfsync":
                import fcntl
                log.f.flush()
                fcntl.fcntl(log.f.fileno(), fcntl.F_FULLFSYNC)
            elif mode == "batch100" and i % 100 == 99:
                log.commit()
        log.close()
        sec = time.perf_counter() - t0
        out[mode] = {"writes_per_sec": round(n / sec), "us_per_write": round(sec / n * 1e6, 1)}
        print(f"  {mode:10s} {out[mode]['writes_per_sec']:>9,} 件/秒")
    return out


CHILD = r"""
import sys
sys.path.insert(0, sys.argv[1])
import wal as W
log = W.WAL(sys.argv[2], sync=sys.argv[3])
i = 0
while True:
    log.append(W.PUT, f"order:{i:07d}".encode(), b"paid")
    if sys.argv[3] == "batch":
        if i % 50 == 49:
            log.commit()
            print(i, flush=True)
    else:
        print(i, flush=True)
    i += 1
"""


def kill_test(rounds=15, mode="always"):
    rng = random.Random(9)
    lost, extra = 0, []
    for r in range(rounds):
        p = fresh(f"kill-{mode}.log")
        proc = subprocess.Popen([sys.executable, "-c", CHILD, str(LESSON), str(p), mode], stdout=subprocess.PIPE, text=True)
        time.sleep(rng.uniform(0.15, 0.4))
        os.kill(proc.pid, signal.SIGKILL)
        acked = [int(x) for x in proc.stdout.read().split()]
        proc.wait()
        state = W.replay(W.WAL(p).recovered)
        last = acked[-1] if acked else -1
        lost += sum(1 for i in range(last + 1) if f"order:{i:07d}".encode() not in state)
        extra.append(len(state) - (last + 1))
    return {"rounds": rounds, "acked_but_lost": lost, "kept_beyond_ack_max": max(extra)}


def torn_test(n=300, trials=500):
    rng = random.Random(3)
    recs = [W.encode(W.PUT, f"k{i}".encode(), os.urandom(rng.randint(1, 80))) for i in range(n)]
    data = b"".join(recs)
    ends = [0]
    for r in recs:
        ends.append(ends[-1] + len(r))
    ok = 0
    for _ in range(trials):
        cut = rng.randint(0, len(data))
        got, good = W.decode(data[:cut])
        want = max(i for i, e in enumerate(ends) if e <= cut)
        ok += len(got) == want and good == ends[want]
    flips_detected = 0
    for _ in range(trials):
        b = bytearray(data)
        pos = rng.randrange(len(b))
        b[pos] ^= 1 << rng.randrange(8)
        got, good = W.decode(bytes(b))
        flips_detected += good <= pos
    return {"trials": trials, "prefix_ok": ok, "bitflip_stopped_before_or_at": flips_detected}


def lsm_bench(n=100_000, limit=2000):
    rng = random.Random(5)
    keys = [f"user:{rng.randrange(10**9):09d}".encode() for _ in range(n)]
    user = sum(len(k) + 32 for k in keys)
    out = {}
    for label, compact_every in (("compact_none", 0), ("compact_every_10", 10)):
        p = fresh(f"lsm-{label}")
        db = L.LSM(p, memtable_limit=limit, sync="never")
        t0 = time.perf_counter()
        flushes = 0
        for k in keys:
            before = db.sstables
            db.put(k, os.urandom(16).hex().encode())
            if db.sstables > before:
                flushes += 1
                if compact_every and flushes % compact_every == 0:
                    db.compact()
        sec = time.perf_counter() - t0
        disk = sum(f.stat().st_size for f in p.iterdir())
        db.reads = 0
        t1 = time.perf_counter()
        for i in range(5000):
            db.get(f"none:{i}".encode())
        miss_us = (time.perf_counter() - t1) / 5000 * 1e6
        miss_reads = db.reads
        db.reads = 0
        t1 = time.perf_counter()
        for k in rng.sample(keys, 5000):
            assert db.get(k) is not None
        hit_us = (time.perf_counter() - t1) / 5000 * 1e6
        out[label] = {"sec": round(sec, 2), "puts_per_sec": round(n / sec), "sstables": db.sstables,
                      "write_amp": round(db.bytes_written / user, 2), "disk_mb": round(disk / 1e6, 1),
                      "miss_reads_per_get": round(miss_reads / 5000, 3), "miss_us": round(miss_us, 1),
                      "hit_reads_per_get": round(db.reads / 5000, 2), "hit_us": round(hit_us, 1)}
        db.close()
        print(f"  {label}: {out[label]}")
    p = fresh("lsm-weak-bloom")
    db = L.LSM(p, memtable_limit=limit, sync="never", bits_per_key=1)
    for k in keys:
        db.put(k, b"v")
    db.reads = 0
    for i in range(5000):
        db.get(f"none:{i}".encode())
    out["bloom_1bit_miss_reads_per_get"] = round(db.reads / 5000, 2)
    out["sstables_weak"] = db.sstables
    db.close()
    p = fresh("sqlite.db")
    con = sqlite3.connect(p)
    con.execute("create table kv (k blob primary key, v blob) without rowid")
    t0 = time.perf_counter()
    with con:
        con.executemany("insert or replace into kv values (?, ?)", ((k, os.urandom(16).hex().encode()) for k in keys))
    sec = time.perf_counter() - t0
    con.close()
    out["sqlite"] = {"sec": round(sec, 2), "puts_per_sec": round(n / sec), "disk_mb": round(p.stat().st_size / 1e6, 1)}
    print(f"  sqlite: {out['sqlite']}")
    return out


def pg_commit(n=1000):
    sys.path.insert(0, str(LESSON.parent))
    from pgsession import Session
    s = Session("W")
    s.run("drop table if exists s9; create table s9 (id int primary key, v text)")
    out = {}
    for mode in ("on", "off"):
        s.run(f"set synchronous_commit = {mode}; truncate s9")
        body = "".join(f"insert into s9 values ({i}, 'paid');\n" for i in range(n))
        t0 = time.perf_counter()
        r = s.run(body, timeout=300)
        out[mode] = {"commits_per_sec": round(n / (time.perf_counter() - t0))}
        assert not r.error, r.error
    s.run("drop table s9")
    s.close()
    return out


def main():
    DATA.mkdir(exist_ok=True)
    res = {}
    print("1. fsync の仕方")
    res["fsync"] = fsync_modes()
    print("2. kill -9")
    res["kill"] = {"always": kill_test(mode="always"), "batch": kill_test(mode="batch")}
    print(f"  {res['kill']}")
    print("3. 書きかけで切れたファイル")
    res["torn"] = torn_test()
    print(f"  {res['torn']}")
    print("4・5. LSM と SQLite")
    res["lsm"] = lsm_bench()
    if "--pg" in sys.argv:
        print("6. PostgreSQL の synchronous_commit")
        res["pg"] = pg_commit()
        print(f"  {res['pg']}")
    shutil.rmtree(DATA)
    out = LESSON / "out"
    out.mkdir(exist_ok=True)
    (out / "storage.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(f"{out / 'storage.json'} に書きました")


if __name__ == "__main__":
    main()
