"""09-01 の実験：ロードバランサ（nginx）の後ろのサーバーを、決まった予定でわざと落とし、成功した要求の割合を測る。

    python 09-cloud/01-review/tools/chaos_lab.py

使うのは手元の nginx:latest と python:3.14-slim だけ（ダウンロードはしない）。ポートは開けない。
コンテナ・ネットワークの名前は uitho-arch- で始まり、最後に必ず消す。
"""

import json
import random
import subprocess
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE.parent
OUT = L / "out"
NET, SUBNET = "uitho-arch-net", "172.30.99"
T, UP, DOWN = 40.0, 4.0, 2.0          # 実験の長さ・落ちるまでの平均・落ちている長さ（秒）
PY = "python:3.14-slim"


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stderr[-400:]}")
    return r.stdout.strip()


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "name=uitho-arch-", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)
    sh("docker", "network", "rm", NET, check=False)


def schedule(seed):
    """[(落ちる時刻, 戻す時刻)]。落ちるまでの時間は平均 UP の指数分布、落ちている長さは DOWN。"""
    rnd, t, out = random.Random(seed), 0.0, []
    while True:
        t += rnd.expovariate(1 / UP)
        if t >= T:
            return out
        out.append((round(t, 2), round(min(t + DOWN, T), 2)))
        t += DOWN


def nginx_conf(n, retry):
    servers = "\n".join(f"    server {SUBNET}.{11 + i}:8000 max_fails=0;" for i in range(n))
    nxt = "error timeout" if retry else "off"
    return f"""events {{}}
http {{
  access_log off;
  upstream app {{
{servers}
  }}
  server {{
    listen 80;
    location / {{
      proxy_pass http://app;
      proxy_connect_timeout 300ms;
      proxy_next_upstream {nxt};
    }}
  }}
}}
"""


CLIENT = r'''
import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
# 0.05 秒ごとに、決まった時刻に1つずつ送る（失敗の応答が遅くても、送る数が減らないように）
dur, gap = float(sys.argv[1]), 0.05
def one(_):
    try:
        urllib.request.urlopen("http://lb/", timeout=2).read()
        return 1
    except Exception:
        return 0
t0, futs = time.time(), []
with ThreadPoolExecutor(64) as ex:
    for i in range(int(dur / gap)):
        time.sleep(max(0, t0 + i * gap - time.time()))
        futs.append(ex.submit(one, i))
    res = [f.result() for f in futs]
print(sum(res), len(res) - sum(res))
'''


def backend(i):
    name = f"uitho-arch-app-{i}"
    sh("docker", "run", "-d", "--name", name, "--network", NET, "--ip", f"{SUBNET}.{11 + i}",
       "-v", f"{L / 'app'}:/app:ro", PY, "python", "/app/server.py")
    return name


def chaos(name, plan, t0):
    for down, up in plan:
        time.sleep(max(0, t0 + down - time.time()))
        sh("docker", "kill", name, check=False)
        time.sleep(max(0, t0 + up - time.time()))
        sh("docker", "start", name, check=False)


def run(label, n, retry, plans):
    names = [backend(i) for i in range(n)]
    conf = OUT / f"nginx-{label}.conf"
    conf.write_text(nginx_conf(n, retry))
    sh("docker", "run", "-d", "--name", "uitho-arch-lb", "--network", NET, "--network-alias", "lb",
       "-v", f"{conf}:/etc/nginx/nginx.conf:ro", "nginx:latest")
    time.sleep(2)
    p = subprocess.Popen(["docker", "run", "--rm", "--network", NET, PY, "python", "-c", CLIENT, str(T)],
                         stdout=subprocess.PIPE, text=True)
    time.sleep(1.0)               # クライアントの起動を待ってから、予定を始める
    t0 = time.time()
    ths = [threading.Thread(target=chaos, args=(nm, pl, t0)) for nm, pl in zip(names, plans)]
    for th in ths:
        th.start()
    ok, ng = map(int, p.communicate()[0].split())
    for th in ths:
        th.join()
    sh("docker", "rm", "-f", "uitho-arch-lb", *names)
    return {"label": label, "servers": n, "retry": retry, "ok": ok, "ng": ng, "success": round(ok / (ok + ng), 4)}


def planned_availability(plan):
    return round(1 - sum(u - d for d, u in plan) / T, 4)


def main():
    OUT.mkdir(exist_ok=True)
    cleanup()
    p1, p2 = schedule(1), schedule(2)
    res = {"T": T, "UP": UP, "DOWN": DOWN, "plans": {"s1": p1, "s2": p2},
           "planned_availability": {"s1": planned_availability(p1), "s2": planned_availability(p2)}, "runs": []}
    try:
        sh("docker", "network", "create", "--subnet", f"{SUBNET}.0/24", NET)
        res["runs"].append(run("one", 1, True, [p1]))
        res["runs"].append(run("two-no-retry", 2, False, [p1, p2]))
        res["runs"].append(run("two-retry", 2, True, [p1, p2]))
        res["runs"].append(run("two-retry-same-zone", 2, True, [p1, p1]))
    finally:
        cleanup()
    (OUT / "chaos.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "plans"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
