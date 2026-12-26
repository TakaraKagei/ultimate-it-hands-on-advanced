"""08-04 の実験：小さなコントローラ（調整のループ）で、本物の docker のコンテナを「望む数」に保つ。

    python 08-virt/04-controller/tools/kube_lab.py

使うのは手元にある python:3.14-slim だけ（ダウンロードはしない）。ポートは開けない。
コンテナ・ネットワークの名前は uitho-k8s- で始まり、ラベル uitho-k8s-rs が付く。最後に必ず消す。
"""

import json
import secrets
import subprocess
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE.parent
OUT = L / "out"
NET = "uitho-k8s-net"
PY = "python:3.14-slim"
APP = str(L / "app")


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stderr[-500:]}")
    return r.stdout.strip()


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "label=uitho-k8s-rs", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)
    sh("docker", "network", "rm", NET, check=False)


def pods(rs):
    """そのレプリカセットのコンテナ [(名前, 状態, 版, 作った時刻)]。"""
    out = sh("docker", "ps", "-a", "--filter", f"label=uitho-k8s-rs={rs}", "--format",
             '{{.Names}}\t{{.State}}\t{{.Label "uitho-k8s-version"}}\t{{.CreatedAt}}')
    return [tuple(line.split("\t")) for line in out.splitlines() if line]


def create(rs, version, delay=0.0):
    name = f"uitho-k8s-{rs}-{secrets.token_hex(3)}"
    sh("docker", "run", "-d", "--name", name, "--hostname", name[10:], "--network", NET, "--network-alias", "web",
       "--label", f"uitho-k8s-rs={rs}", "--label", f"uitho-k8s-version={version}",
       "-e", f"VERSION={version}", "-e", f"START_DELAY={delay}", "-v", f"{APP}:/app:ro", PY, "python", "/app/server.py")
    return name


def reconcile_once(rs, desired, version):
    """1回ぶんの調整。止まったものは消し、足りなければ作り、多ければ新しいものから消す。"""
    ps = pods(rs)
    acts = []
    for n, st, _, _ in ps:
        if st != "running":
            sh("docker", "rm", "-f", n)
            acts.append(("delete-dead", n))
    live = sorted([p for p in ps if p[1] == "running"], key=lambda p: p[3])
    for _ in range(desired - len(live)):
        acts.append(("create", create(rs, version)))
    for n, *_ in reversed(live[desired:] if len(live) > desired else []):
        sh("docker", "stop", "-t", "3", n)
        sh("docker", "rm", "-f", n)
        acts.append(("delete", n))
    return acts


class Level:
    """状態を見る（レベルトリガー）コントローラ：0.5 秒ごとに、今の数と望む数を比べる。"""

    def __init__(self, rs, desired, version="v1"):
        self.rs, self.desired, self.version, self.stop, self.log = rs, desired, version, False, []
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        while not self.stop:
            for a in reconcile_once(self.rs, self.desired, self.version):
                self.log.append((time.time(), *a))
            time.sleep(0.5)


class Edge:
    """出来事だけに反応する（エッジトリガー）コントローラ：docker events の die を見たら1つ作る。"""

    def __init__(self, rs):
        self.rs, self.log = rs, []
        self.connect()

    def connect(self):
        self.p = subprocess.Popen(["docker", "events", "--filter", f"label=uitho-k8s-rs={self.rs}", "--filter", "event=die",
                                   "--format", "{{.Actor.Attributes.name}}"], stdout=subprocess.PIPE, text=True)
        self.t = threading.Thread(target=self.read, args=(self.p,), daemon=True)
        self.t.start()

    def read(self, p):
        for line in p.stdout:
            sh("docker", "rm", "-f", line.strip(), check=False)
            self.log.append((time.time(), "create", create(self.rs, "v1")))

    def disconnect(self):
        self.p.kill()


def remove_rs(rs):
    for n, *_ in pods(rs):
        sh("docker", "rm", "-f", n)


def running(rs):
    return sum(1 for p in pods(rs) if p[1] == "running")


def wait_count(rs, n, limit=30):
    t = time.time()
    while time.time() - t < limit:
        if running(rs) == n and len(pods(rs)) == n:
            return round(time.time() - t, 2)
        time.sleep(0.05)
    raise TimeoutError(f"{rs} が {n} にならない")


def level_test():
    res = {}
    c = Level("web", 3)
    res["start_0_to_3_s"] = wait_count("web", 3)
    res["heal_after_kill_s"] = heal_time("web")
    c.desired = 5
    res["scale_3_to_5_s"] = wait_count("web", 5)
    c.desired = 2
    res["scale_5_to_2_s"] = wait_count("web", 2)
    c.stop = True
    c.t.join()
    remove_rs("web")
    return res


def heal_time(rs):
    victim = pods(rs)[0][0]
    t = time.time()
    sh("docker", "kill", victim)
    while True:
        names = {p[0] for p in pods(rs) if p[1] == "running"}
        if len(names) == 3 and victim not in names:
            return round(time.time() - t, 2)
        time.sleep(0.05)


def edge_vs_level():
    for _ in range(3):
        create("edge", "v1")
    e = Edge("edge")
    time.sleep(1)
    t = time.time()
    sh("docker", "kill", pods("edge")[0][0])
    while running("edge") < 3 and time.time() - t < 10:
        time.sleep(0.05)
    first = {"running": running("edge"), "heal_s": round(time.time() - t, 2)}
    e.disconnect()                     # 見張りの接続が切れた
    sh("docker", "kill", pods("edge")[0][0])
    time.sleep(0.5)
    e.connect()                        # つなぎ直した（切れていたあいだの出来事は届かない）
    time.sleep(5)
    missed = {"running_after_5s": running("edge")}
    e.disconnect()
    c = Level("edge", 3)               # 同じ状態を、レベルトリガーで調整する
    missed["level_heal_s"] = wait_count("edge", 3)
    c.stop = True
    c.t.join()
    remove_rs("edge")
    return {"edge_first": first, "edge_missed": missed}


CLIENT = r'''
import json, sys, time, urllib.request, collections
end = time.time() + float(sys.argv[1])
seen, errs, seq = collections.Counter(), 0, []
while time.time() < end:
    try:
        v = json.load(urllib.request.urlopen("http://web:8000/", timeout=1))["version"]
        seen[v] += 1
        if not seq or seq[-1] != v:
            seq.append(v)
    except Exception:
        errs += 1
        if not seq or seq[-1] != "ERR":
            seq.append("ERR")
    time.sleep(0.05)
print(json.dumps({"seen": seen, "errors": errs, "switches": len(seq) - 1}))
'''


def ready(name):
    r = subprocess.run(["docker", "exec", name, "python", "-c",
                        "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/',timeout=0.5)"],
                       capture_output=True)
    return r.returncode == 0


def rollout(strategy, delay=1.5):
    """v1 を3つ動かしてから v2 に替える。strategy は rolling（maxSurge 1・maxUnavailable 0）か recreate。"""
    names = [create("roll", "v1") for _ in range(3)]
    while not all(ready(n) for n in names):
        time.sleep(0.1)
    p = subprocess.Popen(["docker", "run", "--rm", "--network", NET, PY, "python", "-c", CLIENT, "14"],
                         stdout=subprocess.PIPE, text=True)
    time.sleep(2)
    t = time.time()
    if strategy == "recreate":
        for n in names:
            sh("docker", "rm", "-f", n)
        new = [create("roll", "v2", delay) for _ in range(3)]
        while not all(ready(n) for n in new):
            time.sleep(0.1)
    else:
        for old in names:
            n = create("roll", "v2", delay)          # 1つ足して（maxSurge 1）
            while not ready(n):                       # 準備ができるまで待ち（maxUnavailable 0）
                time.sleep(0.1)
            sh("docker", "stop", "-t", "3", old)      # それから古いものを1つ止める
            sh("docker", "rm", "-f", old)
    took = round(time.time() - t, 2)
    out = json.loads(p.communicate()[0])
    remove_rs("roll")
    return {"took_s": took, **out}


def main():
    OUT.mkdir(exist_ok=True)
    cleanup()
    try:
        sh("docker", "network", "create", NET)
        res = {"level": level_test()}
        res["edge_vs_level"] = edge_vs_level()
        res["rolling"] = rollout("rolling")
        res["recreate"] = rollout("recreate")
    finally:
        cleanup()
    (OUT / "kube.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
