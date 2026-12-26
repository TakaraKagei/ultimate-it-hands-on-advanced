"""12-05 の実験：わざと壊して、フロントの 2 つの作り方を比べる。

    python 12-ops/05-chaos/tools/chaos_lab.py

各回：全部のサービスを動かし、1 秒に 40 件を 24 秒送る。8〜16 秒の間だけ壊し、16 秒で元に戻す。
壊し方：kill_b（item の b を止める）・slow_b（b を 800ms 遅く）・error_b（b が 500 を返す）・recs_down（おすすめを止める）
結果：fixtures/client.jsonl・fixtures/frontend.jsonl（時刻は各回の始まりからのミリ秒）。各回の終わりに全部止める。
"""

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
PY = sys.executable
BACK = {"a": 8741, "b": 8742, "c": 8743, "recs": 8744}
FRONT = 8740
RATE, SEC, FAULT_AT, FIX_AT = 40, 24, 8, 16
EXPERIMENTS = ["kill_b", "slow_b", "error_b", "recs_down"]


def start_backend(name):
    return subprocess.Popen([PY, str(L / "lab" / "backend.py"), name, str(BACK[name])])


def fault(port, mode):
    urllib.request.urlopen(f"http://127.0.0.1:{port}/_fault?mode={mode}", timeout=2).read()


def one(t0, due):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{FRONT}/page", timeout=10) as r:
            body, code = json.loads(r.read()), r.status
    except urllib.error.HTTPError as e:
        body, code = {}, e.code
    except Exception:
        body, code = {}, 0
    return {"t_ms": round((due - t0) / 1e6, 1), "ms": round((time.time_ns() - due) / 1e6, 1), "code": code,
            "degraded": bool(body.get("degraded"))}


def run(config, exp, flog):
    procs = {n: start_backend(n) for n in BACK}
    mark = flog.stat().st_size if flog.exists() else 0
    front = subprocess.Popen([PY, str(L / "lab" / "frontend.py"), str(FRONT), config, str(flog)])
    out = []
    try:
        time.sleep(1.2)
        t0 = time.time_ns() + 100_000_000
        futs = []
        done_fault = done_fix = False
        with ThreadPoolExecutor(max_workers=300) as pool:
            for i in range(RATE * SEC):
                due = t0 + int(i * 1e9 / RATE)
                d = (due - time.time_ns()) / 1e9
                if d > 0:
                    time.sleep(d)
                el = (due - t0) / 1e9
                if not done_fault and el >= FAULT_AT:
                    done_fault = True
                    if exp == "kill_b":
                        procs["b"].terminate(); procs["b"].wait()
                    elif exp == "recs_down":
                        procs["recs"].terminate(); procs["recs"].wait()
                    else:
                        fault(BACK["b"], exp.split("_")[0])
                if not done_fix and el >= FIX_AT:
                    done_fix = True
                    if exp == "kill_b":
                        procs["b"] = start_backend("b")
                    elif exp == "recs_down":
                        procs["recs"] = start_backend("recs")
                    else:
                        fault(BACK["b"], "ok")
                futs.append(pool.submit(one, t0, due))
            out = [f.result() for f in futs]
    finally:
        for p in [front, *procs.values()]:
            p.terminate()
            p.wait()
    for r in out:
        r.update(config=config, exp=exp)
    with open(flog, encoding="utf-8") as f:
        f.seek(mark)
        rows = [json.loads(x) for x in f if x.strip()]
    for r in rows:
        r["t_ms"] = round((r.pop("t_ns") - t0) / 1e6, 1)
        r.update(config=config, exp=exp)
    return out, rows


if __name__ == "__main__":
    tmp = L / "out" / "frontend-raw.jsonl"
    tmp.parent.mkdir(exist_ok=True)
    tmp.unlink(missing_ok=True)
    cli, fro = [], []
    for config in ("naive", "resilient"):
        for exp in EXPERIMENTS:
            c, f = run(config, exp, tmp)
            cli += c
            fro += f
            bad = sum(r["code"] != 200 for r in c if FAULT_AT * 1000 <= r["t_ms"] < FIX_AT * 1000)
            print(f"{config:9s} {exp:9s} 壊した間の失敗 {bad} / {RATE * (FIX_AT - FAULT_AT)}")
    (L / "fixtures" / "client.jsonl").write_text("".join(json.dumps(r) + "\n" for r in cli), encoding="utf-8")
    (L / "fixtures" / "frontend.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in fro), encoding="utf-8")
