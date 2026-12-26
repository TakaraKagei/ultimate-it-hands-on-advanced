"""12-01 の実験 1：注文 API に、決まった速さで 60 秒間アクセスし、利用者の側とサーバーの側の両方で記録する。

    python 12-ops/01-slo/tools/load.py

最初の 30 秒はふつう、次の 20 秒は在庫の仕組みが不調、最後の 10 秒はふつうに戻す。
1 秒に 40 回（メニュー 6 割・注文 3 割・見回り 1 割）。結果は fixtures/requests.jsonl（利用者の側）と fixtures/server.jsonl（サーバーの側）。
"""

import json
import random
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
PORT, RATE = 8701, 40
PHASES = [("normal", 30), ("degraded", 20), ("normal", 10)]


def call(base, path, t0):
    req = urllib.request.Request(base + path, method="POST" if path == "/orders" else "GET", data=b"{}" if path == "/orders" else None)
    s = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=2) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except OSError:
        code = 0                                    # 2 秒で返ってこない・つながらない
    return {"t": round(time.time() - t0, 3), "path": path, "status": code, "client_ms": round((time.perf_counter() - s) * 1000, 1)}


if __name__ == "__main__":
    out = L / "out"
    out.mkdir(exist_ok=True)
    slog = out / "server.jsonl"
    slog.unlink(missing_ok=True)
    srv = subprocess.Popen([sys.executable, str(L / "app" / "order_api.py"), str(PORT), str(slog)])
    base = f"http://127.0.0.1:{PORT}"
    time.sleep(1)
    rng = random.Random(7)
    results, lock = [], threading.Lock()
    try:
        with ThreadPoolExecutor(max_workers=64) as pool:
            t0 = time.time()
            n = 0
            for mode, sec in PHASES:
                urllib.request.urlopen(f"{base}/_mode?m={mode}").read()
                end = time.time() + sec
                while time.time() < end:
                    r = rng.random()
                    path = "/menu" if r < 0.6 else "/orders" if r < 0.9 else "/healthz"
                    fut = pool.submit(call, base, path, t0)
                    fut.add_done_callback(lambda f, m=mode: (lock.acquire(), results.append({**f.result(), "phase": m}), lock.release()))
                    n += 1
                    time.sleep(max(0, t0 + n / RATE - time.time()))
    finally:
        time.sleep(2.5)
        srv.terminate()
        srv.wait()
    results.sort(key=lambda x: x["t"])
    (L / "fixtures" / "requests.jsonl").write_text("".join(json.dumps(x) + "\n" for x in results), encoding="utf-8")
    srv_rows = [json.loads(x) for x in slog.read_text().splitlines()]
    t_first = min(x["t"] for x in srv_rows)
    for x in srv_rows:
        x["t"] = round(x["t"] - t_first, 3)
    (L / "fixtures" / "server.jsonl").write_text("".join(json.dumps(x) + "\n" for x in srv_rows), encoding="utf-8")
    bad = sum(x["status"] >= 500 or x["status"] == 0 for x in results)
    print(f"送った {len(results)} 回、サーバーの記録 {len(srv_rows)} 行、失敗（5xx・時間切れ）{bad} 回")
