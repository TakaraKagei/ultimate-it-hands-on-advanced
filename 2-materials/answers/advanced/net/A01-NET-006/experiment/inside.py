"""コンテナの中で動かす実験（exp_dns.py から呼ぶ）。結果を JSON で標準出力に出す。

    python3 inside.py ttl 30        # TTL 30秒で、5つのキャッシュが別々の時刻に覚えたあと、切り替える
    python3 inside.py minttl        # TTL 5秒なのに、120秒覚えるキャッシュ
    python3 inside.py lower         # 先に TTL を60→5に下げてから、切り替える
    python3 inside.py negative      # ない名前を引いたあとで、名前を足す
    python3 inside.py public        # インターネットの DNS で、DNSSEC と DMARC を見る
"""

import json
import shutil
import subprocess
import sys
import threading
import time

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/net/A01-NET-006"


def setup():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/03-net/06-dns", WS)
    shutil.copy(f"{SOL}/dnsmsg.py", WS)
    start("tools/auth_server.py 5300 zone.json")


def start(cmd):
    p = subprocess.Popen(f"exec python3 {cmd}", shell=True, cwd=WS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.3)
    return p


def sh(cmd):
    return subprocess.run(cmd, shell=True, cwd=WS, capture_output=True, text=True).stdout


def watch(results, key, port, name, secs, delay=0.0):
    time.sleep(delay)
    out = sh(f"python3 tools/watch.py {port} {name} {secs} 0.5")
    results[key] = {"start": delay, "timeline": json.loads(out)}


def run_watchers(specs):
    res, ts = {}, []
    for key, port, name, secs, delay in specs:
        t = threading.Thread(target=watch, args=(res, key, port, name, secs, delay))
        t.start()
        ts.append(t)
    return res, ts


def switch_time(r, new):
    """新しい答えに変わった時刻（全体の時刻で）。"""
    for t, a in r["timeline"]:
        if a == new:
            return round(r["start"] + t, 2)
    return None


def ttl(t):
    setup()
    t = int(t)
    sh(f"python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.5 {t}")
    for i in range(5):
        start(f"tools/resolver.py {5301 + i} 5300")
    change = t + 2
    total = change + t + 6
    specs = [(f"r{i}", 5301 + i, "menu.shop.test", total - i * t / 5, i * t / 5) for i in range(5)]
    t0 = time.monotonic()
    res, ts = run_watchers(specs)
    time.sleep(change - (time.monotonic() - t0))
    sh("python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.9")
    for x in ts:
        x.join()
    stale = {k: round(switch_time(v, "10.0.0.9") - change, 2) for k, v in res.items()}
    print(json.dumps({"ttl": t, "change": change, "stale": stale, "watch": res}))


def minttl():
    setup()
    sh("python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.5 5")
    start("tools/resolver.py 5301 5300")
    start("tools/resolver.py 5302 5300 --min-ttl 120")
    t0 = time.monotonic()
    res, ts = run_watchers([("normal", 5301, "menu.shop.test", 140, 0), ("min120", 5302, "menu.shop.test", 140, 0)])
    time.sleep(6 - (time.monotonic() - t0))
    sh("python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.9")
    for x in ts:
        x.join()
    print(json.dumps({"change": 6, "stale": {k: round(switch_time(v, "10.0.0.9") - 6, 2) for k, v in res.items()},
                      "watch": res}))


def lower():
    setup()
    sh("python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.5 60")
    start("tools/resolver.py 5301 5300")
    t0 = time.monotonic()
    res, ts = run_watchers([("r", 5301, "menu.shop.test", 80, 0)])
    time.sleep(3 - (time.monotonic() - t0))
    sh("python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.5 5")      # 3秒目：TTL を5に下げる
    time.sleep(64 - (time.monotonic() - t0))
    sh("python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.9")        # 64秒目：切り替える
    for x in ts:
        x.join()
    print(json.dumps({"lowered": 3, "change": 64, "stale": round(switch_time(res["r"], "10.0.0.9") - 64, 2), "watch": res}))


def negative():
    setup()
    start("tools/resolver.py 5301 5300")
    t0 = time.monotonic()
    res, ts = run_watchers([("r", 5301, "new.shop.test", 45, 0)])
    time.sleep(3 - (time.monotonic() - t0))
    sh("python3 tools/set_record.py zone.json new.shop.test A 10.0.0.7 30")
    for x in ts:
        x.join()
    print(json.dumps({"added": 3, "visible": switch_time(res["r"], "10.0.0.7"), "watch": res}))


def public():
    out = {}
    for name, cmd in (("signed", "dig +dnssec isc.org A @1.1.1.1"),
                      ("broken", "dig dnssec-failed.org A @1.1.1.1"),
                      ("broken_cd", "dig +cd dnssec-failed.org A @1.1.1.1"),
                      ("dmarc", "dig +short TXT _dmarc.google.com @1.1.1.1"),
                      ("spf", "dig +short TXT google.com @1.1.1.1")):
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20)
        out[name] = r.stdout
    out["spf"] = "\n".join(line for line in out["spf"].splitlines() if "v=spf1" in line)   # SPF の行だけ残す
    print(json.dumps(out))


if __name__ == "__main__":
    {"ttl": ttl, "minttl": minttl, "lower": lower, "negative": negative, "public": public}[sys.argv[1]](*sys.argv[2:])
