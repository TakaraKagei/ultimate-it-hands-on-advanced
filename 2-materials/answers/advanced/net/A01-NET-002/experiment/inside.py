"""コンテナの中で動かす実験（exp_tcp.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import os
import shutil
import subprocess
import sys
import time

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/net/A01-NET-002"
sys.path.insert(0, SOL)
import tcpmodel as M  # noqa: E402

MB = 1_000_000


def sh(cmd, **kw):
    return subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True, cwd=WS, **kw).stdout


def netem(rtt, rate="100mbit", loss=0):
    sh(f"sh tools/netem.sh {rtt} {rate} {loss}")


class Server:
    def __init__(self, cc=None, trace=None):
        env = dict(os.environ, PYTHONPATH=SOL)
        if cc:
            env["UITHO_CC"] = cc
        args = [sys.executable, "tools/bulk.py", "serve", "9000"] + ([trace] if trace else [])
        self.p = subprocess.Popen(args, cwd=WS, env=env)
        time.sleep(0.5)

    def stop(self):
        time.sleep(0.5)                  # 送る側が記録を書き終えるのを待つ
        self.p.kill()
        self.p.wait()


def get(size, rcvbuf=None):
    out = sh(f"python3 tools/bulk.py get 9000 {size}" + (f" {rcvbuf}" if rcvbuf else ""))
    return float(out.split()[1].rstrip("秒"))


def best(size, n=3, **kw):
    return min(get(size, **kw) for _ in range(n))


def sec_sizes(out):
    srv = Server()
    # A. 大きさと遅延
    rows = []
    for rtt in (10, 50, 100, 200):
        netem(rtt)
        for size in (100_000, 1 * MB, 10 * MB):
            t = best(size)
            rows.append({"rtt": rtt, "size": size, "sec": t, "model": M.transfer_time(size, rtt / 1000, 100e6)})
    out["sizes"] = rows
    srv.stop()


def sec_rcvbuf(out):
    srv = Server()
    # C. 受信バッファ
    rows = []
    for rtt in (10, 50, 100, 200):
        netem(rtt)
        for rb in (None, 65536):
            t = best(4 * MB, n=2, rcvbuf=rb)
            rows.append({"rtt": rtt, "rcvbuf": rb, "mbps": 4 * MB * 8 / t / 1e6})
    out["rcvbuf"] = rows
    srv.stop()


def sec_loss(out):
    # D. 損失と輻輳制御
    rows = []
    for cc in ("cubic", "reno"):
        srv = Server(cc=cc)
        for loss in (0, 0.1, 0.5, 1, 2):
            netem(50, "100mbit", loss)
            t = best(5 * MB, n=2)
            rows.append({"cc": cc, "loss": loss, "mbps": 5 * MB * 8 / t / 1e6})
        srv.stop()
    out["loss"] = rows


def sec_traces(out):
    # B. cwnd の記録
    traces = {}
    for name, cc, loss in (("cubic0", "cubic", 0), ("cubic", "cubic", 0.2), ("reno", "reno", 0.2)):
        tr = f"/tmp/trace_{name}.jsonl"
        if os.path.exists(tr):
            os.unlink(tr)
        srv = Server(cc=cc, trace=tr)
        netem(100, "100mbit", loss)
        t = get(20 * MB)
        srv.stop()
        rec = json.loads(open(tr).read().splitlines()[-1])
        s = rec["samples"]
        traces[name] = {"sec": t, "t": [x["t_ms"] for x in s], "cwnd": [x["snd_cwnd"] for x in s],
                        "rtt": [x["rtt_us"] / 1000 for x in s], "ssthresh": [x["snd_ssthresh"] for x in s],
                        "retrans": s[-1]["total_retrans"], "mss": s[-1]["snd_mss"]}
    out["traces"] = traces


def sec_images(out):
    # E. 山田さんの画像の取得
    img = subprocess.Popen([sys.executable, "tools/image_server.py", "8000"], cwd=WS)
    time.sleep(0.5)
    rows = []
    for rtt, rate in ((10, "50mbit"), (150, "50mbit"), (150, "200mbit")):
        netem(rtt, rate)
        for name, cmd in (("yamada", "python3 review/sync_images.py 50"), ("keepalive", f"python3 {SOL}/sync_fixed.py 50 1"),
                          ("fixed", f"python3 {SOL}/sync_fixed.py 50 6")):
            o = sh(cmd)
            rows.append({"rtt": rtt, "rate": rate, "who": name, "sec": float(o.split()[2].split("秒")[0]), "out": o.strip()})
    img.kill()
    out["images"] = rows
    # F. TIME_WAIT
    sh("sh tools/netem.sh off")
    srv = Server()  # TIME_WAIT を数える
    for _ in range(300):
        get(1000)
    tw = sh("ss -tan state time-wait | tail -n +2 | wc -l")
    srv.stop()
    out["time_wait"] = int(tw.strip())


def main(section):
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/03-net/02-tcp", WS)
    out = {}
    globals()[f"sec_{section}"](out)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
