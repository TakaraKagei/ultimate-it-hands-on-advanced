"""12-04 の実験：お店の API に、いろいろな負荷をかける。

    python 12-ops/04-load/tools/load_lab.py

1. ramp      ：開いた型。1 秒あたり 50〜300 件に、8 秒ずつ上げる（係 4 人・待ちの上限 40）
2. unbounded ：開いた型。1 秒あたり 230 件を 10 秒（待ちの上限なし）
3. closed    ：閉じた型。8 人が、返事が来たら 50ms 考えて次を送る（10 秒ごとに 1 秒止まる。待ちの上限なし）
4. open      ：開いた型。closed と同じくらいの量を、決まった間隔で送る（同じ止まり方）
結果：fixtures/client-<名前>.jsonl・fixtures/server-<名前>.jsonl（時刻は、その回の最初に送るはずだった時刻からのミリ秒）。各回の終わりにサーバーを止める。
"""

import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

L = Path(__file__).resolve().parent.parent
PORT = 8731
URL = f"http://127.0.0.1:{PORT}/buy"


def one(intended_ns):
    sent = time.time_ns()
    try:
        with urllib.request.urlopen(URL, timeout=5) as r:
            r.read()
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception:
        code = 0
    done = time.time_ns()
    return {"intended_ns": intended_ns, "sent_ns": sent, "done_ns": done, "status": code}


def open_loop(steps):
    """steps：[(1 秒あたりの件数, 秒)]。決まった時刻に送る（返事を待たない）。"""
    out, futs = [], []
    with ThreadPoolExecutor(max_workers=600) as pool:
        t = time.time_ns() + 200_000_000
        for rate, sec in steps:
            gap = 1e9 / rate
            n = int(rate * sec)
            for i in range(n):
                due = int(t + i * gap)
                d = (due - time.time_ns()) / 1e9
                if d > 0:
                    time.sleep(d)
                futs.append((rate, pool.submit(one, due)))
            t += int(n * gap)
        for rate, f in futs:
            r = f.result()
            r["rate"] = rate
            out.append(r)
    return out


def closed_loop(users, sec, think=0.05):
    out, lock = [], threading.Lock()
    stop = time.time_ns() + int(sec * 1e9)

    def user():
        while time.time_ns() < stop:
            r = one(time.time_ns())          # 次を送ろうと思った時刻 ＝ 前の返事が来た時刻
            with lock:
                out.append(r)
            time.sleep(think)
    ths = [threading.Thread(target=user) for _ in range(users)]
    for th in ths:
        th.start()
    for th in ths:
        th.join()
    return out


def run(name, server_args, fn):
    slog = L / "fixtures" / f"server-{name}.jsonl"
    slog.unlink(missing_ok=True)
    p = subprocess.Popen([sys.executable, str(L / "app" / "shop_api.py"), str(PORT), str(slog), *map(str, server_args)])
    try:
        time.sleep(1.0)
        res = fn()
    finally:
        p.terminate()
        p.wait()
    res.sort(key=lambda r: r["intended_ns"])
    t0 = res[0]["intended_ns"]                       # 時刻は、最初に送るはずだった時刻からのミリ秒にする
    ms = lambda ns: round((ns - t0) / 1e6, 3)
    cli = [{"intended_ms": ms(r["intended_ns"]), "sent_ms": ms(r["sent_ns"]), "done_ms": ms(r["done_ns"]), "status": r["status"],
            **({"rate": r["rate"]} if "rate" in r else {})} for r in res]
    srv = [json.loads(x) for x in slog.read_text(encoding="utf-8").splitlines()]
    srv = [{"arrive_ms": ms(r["arrive_ns"]), "start_ms": ms(r["start_ns"]), "end_ms": ms(r["end_ns"]), "status": r["status"]} for r in srv]
    srv.sort(key=lambda r: r["arrive_ms"])
    (L / "fixtures" / f"client-{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in cli), encoding="utf-8")
    slog.write_text("".join(json.dumps(r) + "\n" for r in srv), encoding="utf-8")
    ok = sum(r["status"] == 200 for r in res)
    print(f"{name}: {len(res)} 件、成功 {ok}、断られた {sum(r['status'] == 503 for r in res)}、ほか {len(res) - ok - sum(r['status'] == 503 for r in res)}")
    return res


if __name__ == "__main__":
    run("ramp", [4, 40], lambda: open_loop([(r, 8) for r in (50, 100, 125, 150, 160, 175, 200, 250, 300)]))
    run("unbounded", [4, -1], lambda: open_loop([(230, 10)]))
    c = run("closed", [4, -1, 10, 1.0], lambda: closed_loop(8, 30))
    rate = round(len(c) / 30)
    print(f"closed の量：1 秒あたり約 {rate} 件")
    run("open", [4, -1, 10, 1.0], lambda: open_loop([(rate, 30)]))
