"""コンテナの中で動かす実験（exp_lb.py から呼ぶ）。結果を JSON で標準出力に出す。

    python3 inside.py strategy rr      # 1台がときどき止まる3台に、毎秒150件・20秒
    python3 inside.py fail health      # 途中で1台を止めて戻す（health か nohealth）
    python3 inside.py l4l7             # 4本の接続を使い回すとき、L4 と L7 の振り分け
    python3 inside.py retry yamada     # 山田さんのロードバランサ（yamada か ours）
"""

import json
import shutil
import subprocess
import sys
import time

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/net/A01-NET-005"


def setup():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/03-net/05-lb", WS)
    for f in ("balancer.py", "health.py"):
        shutil.copy(f"{SOL}/{f}", WS)


def start(cmd):
    return subprocess.Popen(f"exec python3 {cmd}", shell=True, cwd=WS, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)


def backends(pause=True):
    ps = [start("tools/backend.py 9001 --delay 10"), start("tools/backend.py 9002 --delay 10")]
    ps.append(start("tools/backend.py 9003 --delay 10" + (" --pause-every 2 --pause 400" if pause else "")))
    time.sleep(0.5)
    return ps


def load(port, *args):
    r = subprocess.run(["python3", "tools/loadgen.py", str(port), *map(str, args)], cwd=WS, capture_output=True, text=True)
    return json.loads(r.stdout)


def stats():
    out = {}
    for p in (9001, 9002, 9003):
        r = subprocess.run(["curl", "-s", f"http://127.0.0.1:{p}/stats"], capture_output=True, text=True)
        out[p] = json.loads(r.stdout) if r.stdout else None
    return out


def strategy(name):
    setup()
    backends(pause=name != "rr-nopause")
    s = "rr" if name == "rr-nopause" else name
    start(f"tools/lb.py 8000 9001,9002,9003 --strategy {s}")
    time.sleep(1.5)
    print(json.dumps({"strategy": name, "result": load(8000, 150, 20)}))


def fail(mode):
    setup()
    ps = backends(pause=False)
    lb = start("tools/lb.py 8000 9001,9002,9003" + (" --no-health" if mode == "nohealth" else ""))
    time.sleep(2.5)
    gen = subprocess.Popen(["python3", "tools/loadgen.py", "8000", "150", "20"], cwd=WS, stdout=subprocess.PIPE, text=True)
    time.sleep(5)
    ps[1].kill()                                     # 5秒目に 9002 を止める
    ps[1].wait()
    time.sleep(7)
    start("tools/backend.py 9002 --delay 10")        # 12秒目に戻す
    out, _ = gen.communicate()
    lb.kill()
    log = [line for line in lb.stdout.read().splitlines() if "down" in line or "up" in line]
    print(json.dumps({"mode": mode, "result": json.loads(out), "lb_log": log}))


def l4l7():
    setup()
    backends(pause=False)
    start("tools/lb.py 8000 9001,9002,9003")
    start("tools/l4.py 8100 9001,9002,9003")
    time.sleep(1.5)
    print(json.dumps({"l7": load(8000, "--keepalive", 4, 10), "l4": load(8100, "--keepalive", 4, 10)}))


def retry(which):
    setup()
    backends(pause=True)
    cmd = "review/yamada_lb.py 8000 9001,9002,9003" if which == "yamada" else "tools/lb.py 8000 9001,9002,9003"
    start(cmd)
    time.sleep(1.5)
    r = load(8000, 100, 20)
    time.sleep(1.0)
    st = stats()
    print(json.dumps({"which": which, "result": r, "stats": st,
                      "orders": sum(v["orders"] for v in st.values()),
                      "lost_replies": sum(v["lost_replies"] for v in st.values())}))


if __name__ == "__main__":
    {"strategy": strategy, "fail": fail, "l4l7": lambda _=None: l4l7(), "retry": retry}[sys.argv[1]](*sys.argv[2:])
