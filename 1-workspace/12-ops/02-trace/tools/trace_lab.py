"""12-02 の実験：5 つのサービスを動かし、300 件の注文を送って、スパンと記録を集める。

    python 12-ops/02-trace/tools/trace_lab.py

結果は fixtures/spans.jsonl・fixtures/logs.jsonl（時刻は、実験の始まりからのナノ秒）。終わったら、サービスを全部止める。
"""

import json
import random
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
PORTS = {"gateway": 8711, "order": 8712, "inventory": 8713, "payment": 8714, "pricing": 8715}


def send(i, items):
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:8711/order?id={i}&items={items}", timeout=10) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    return {"id": i, "items": items, "status": code, "ms": round((time.perf_counter() - t) * 1000, 1)}


if __name__ == "__main__":
    out = L / "out"
    out.mkdir(exist_ok=True)
    for p in out.glob("*.jsonl"):
        p.unlink()
    procs = [subprocess.Popen([sys.executable, str(L / "lab" / "services.py"), r, str(p), str(out)]) for r, p in PORTS.items()]
    try:
        time.sleep(1.5)
        t0 = time.time_ns()
        rng = random.Random(12)
        with ThreadPoolExecutor(max_workers=4) as pool:
            res = list(pool.map(lambda i: send(i, rng.choice([1, 2, 3, 4, 12])), range(1, 301)))
        time.sleep(0.5)
    finally:
        for p in procs:
            p.terminate()
            p.wait()
    spans = [json.loads(x) for p in sorted(out.glob("spans-*.jsonl")) for x in p.read_text(encoding="utf-8").splitlines()]
    logs = [json.loads(x) for p in sorted(out.glob("logs-*.jsonl")) for x in p.read_text(encoding="utf-8").splitlines()]
    for s in spans:
        s["start_ns"] -= t0
        s["end_ns"] -= t0
    for g in logs:
        g["t_ns"] -= t0
    spans.sort(key=lambda s: s["start_ns"])
    logs.sort(key=lambda g: g["t_ns"])
    (L / "fixtures" / "spans.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in spans), encoding="utf-8")
    (L / "fixtures" / "logs.jsonl").write_text("".join(json.dumps(g, ensure_ascii=False) + "\n" for g in logs), encoding="utf-8")
    (L / "fixtures" / "requests.json").write_text(json.dumps(res) + "\n", encoding="utf-8")
    ms = sorted(r["ms"] for r in res)
    print(f"注文 {len(res)} 件（失敗 {sum(r['status'] >= 500 for r in res)}）、スパン {len(spans)}、記録 {len(logs)}、p50 {ms[149]}ms、p99 {ms[296]}ms")
