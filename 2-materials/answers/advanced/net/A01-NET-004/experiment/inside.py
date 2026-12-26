"""コンテナの中で動かす実験（exp_http2.py から呼ぶ）。結果を JSON で標準出力に出す。

    python3 inside.py loss 2        # 往復100ミリ秒・損失2% で、3つのやり方を7回ずつ
    python3 inside.py seq           # HTTP/1.1・1本の接続
    python3 inside.py public        # インターネットの本物のサーバーで、HTTP/2 と HTTP/3 の握手をくらべる
"""

import json
import shutil
import statistics
import subprocess
import sys
import time

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/net/A01-NET-004"
N, SIZE, TRIALS = 60, 30000, 7


def sh(cmd, cwd=WS):
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)


def setup():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/03-net/04-http2", WS)
    shutil.copy(f"{SOL}/h2frames.py", WS)
    for cmd in (f"tools/h2_server.py 8080 {SIZE}", f"tools/h2_server.py 8082 {SIZE} --fifo", f"tools/h1_server.py 8081 {SIZE}"):
        subprocess.Popen(f"python3 {cmd}", shell=True, cwd=WS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)


def run(mode, port=""):
    r = sh(f"python3 tools/loadtime.py {mode} {N} {port}")
    return json.loads(r.stdout)


def loss(p):
    setup()
    sh(f"sh tools/netem.sh 100 {p}")
    out = {}
    for name, mode, port in (("h1x6", "h1x6", ""), ("h2", "h2", "8080"), ("h2fifo", "h2", "8082")):
        trials = []
        for _ in range(TRIALS):
            r = run(mode, port)
            d = sorted(r["done"])
            trials.append({"total": r["total"], "first": d[0], "median": statistics.median(d), "done": d})
        out[name] = trials
    print(json.dumps({"loss": float(p), "results": out}))


def seq():
    setup()
    sh("sh tools/netem.sh 100 0")
    r = run("h1")
    c = sh(f"sh tools/fetch.sh h1 {N}; sh tools/fetch.sh h1x6 {N}; sh tools/fetch.sh h2 {N}")
    print(json.dumps({"h1": r["total"], "curl": c.stdout.strip().splitlines()}))


def public():
    rows = []
    for v in ("--http2", "--http3-only"):
        for _ in range(5):
            r = sh(f"curl -s {v} -o /dev/null -m 10 -w '%{{http_version}} %{{time_connect}} %{{time_appconnect}} %{{time_starttransfer}}' https://www.google.com/", cwd="/")
            rows.append(r.stdout.split())
            time.sleep(0.5)
    print(json.dumps({"public": rows}))


if __name__ == "__main__":
    {"loss": lambda: loss(sys.argv[2]), "seq": seq, "public": public}[sys.argv[1]]()
