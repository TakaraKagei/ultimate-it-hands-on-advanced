"""コンテナ（--privileged）の中で動かす実験（exp_incident.py から呼ぶ）。

    python3 inside.py incident OUT   # 障害の記録：3店のレジのログ、サーバーのログ、本店と store007 のパケット
    python3 inside.py matrix         # store007 で、設定ごと・大きさごとに、かかった時間を測る（JSON を出す）
"""

import json
import shutil
import subprocess
import sys
import time

WS = "/tmp/ws"


def sh(cmd, check=True):
    return subprocess.run(cmd, shell=True, cwd=WS, capture_output=True, text=True, check=check).stdout


def bg(cmd):
    return subprocess.Popen(cmd, shell=True, cwd=WS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def setup():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/03-net/08-incident", WS)
    sh("mkdir -p out && sh tools/lab.sh up")
    bg("ip netns exec hq python3 tools/menu_server.py 8080 out/server.log")
    time.sleep(0.5)


def incident(out):
    setup()
    caps = [bg("ip netns exec hq tcpdump -i a0 -s 200 -U -w out/hq-a0.pcap 'tcp port 8080 or icmp'"),
            bg("ip netns exec store007 tcpdump -i e0 -s 200 -U -w out/store007-e0.pcap 'tcp port 8080 or icmp'")]
    time.sleep(1)
    jobs = [bg(f"ip netns exec store{n} python3 tools/pos_client.py {h} store-{n} out/pos-{n}.log 18 5")
            for n, h in (("001", "10.0.2.10"), ("012", "10.0.2.10"), ("007", "10.0.1.10"))]
    for j in jobs:
        j.wait()
    time.sleep(1)
    for c in caps:
        c.terminate()
        c.wait()
    for f in ("server.log", "pos-001.log", "pos-012.log", "pos-007.log", "hq-a0.pcap", "store007-e0.pcap"):
        shutil.copy(f"{WS}/out/{f}", f"{out}/{f}")
    # ICMP を通したときのパケット（チェックの材料）
    sh("sh tools/lab.sh icmp on")
    c = bg("ip netns exec hq tcpdump -i a0 -s 200 -U -w out/hq-a0-icmp-on.pcap 'tcp port 8080 or icmp'")
    time.sleep(1)
    sh("ip netns exec store007 python3 tools/pos_client.py 10.0.1.10 store-007 out/x.log 9 5")
    time.sleep(1)
    c.terminate()
    c.wait()
    shutil.copy(f"{WS}/out/hq-a0-icmp-on.pcap", f"{out}/hq-a0-icmp-on.pcap")


def one(size, timeout):
    t0 = time.monotonic()
    r = subprocess.run(f"ip netns exec store007 python3 -c \"import sys; sys.path.insert(0,'tools'); import pos_client as P; "
                       f"print(P.fetch('10.0.1.10','store-007','m',{size},{timeout}))\"",
                       shell=True, cwd=WS, capture_output=True, text=True)
    ok = r.returncode == 0
    return {"size": size, "ok": ok, "s": round(time.monotonic() - t0, 3)}


def matrix():
    setup()
    sizes = [1300, 1400, 6000, 80000]
    res = {}
    cases = [("icmp_off", "icmp off", "mss off", "probe off"),
             ("icmp_on", "icmp on", "mss off", "probe off"),
             ("mss1340", "icmp off", "mss 1340", "probe off"),
             ("probe", "icmp off", "mss off", "probe on")]
    for name, a, b, c in cases:
        for x in (a, b, c):
            sh(f"sh tools/lab.sh {x}")
        rows = []
        for s in sizes:
            sh("ip netns exec hq ip route flush cache")
            rows.append(one(s, 60))
        # 2回目（本店が経路の MTU を覚えたあと）
        rows.append(dict(one(80000, 60), second=True))
        res[name] = rows
    sh("sh tools/lab.sh icmp off && sh tools/lab.sh mss off && sh tools/lab.sh probe off")
    sh("sh tools/lab.sh icmp on")
    sh("ip netns exec hq ip route flush cache")
    one(6000, 10)
    res["pmtu_cache"] = sh("ip netns exec hq ip route get 10.7.0.2").strip()
    print(json.dumps(res))


if __name__ == "__main__":
    {"incident": incident, "matrix": matrix}[sys.argv[1]](*sys.argv[2:])
