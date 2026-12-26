"""08-03 の実験：Compose がしていることを、docker のコマンドだけで1つずつ再現して測る。

    python 08-virt/03-compose/tools/compose_lab.py

使うのは手元にある postgres:18 と python:3.14-slim だけ（ダウンロードはしない）。ポートは開けない。
作るネットワークとコンテナは uitho-cmp- で始まり、最後に必ず消す。DB のパスワードは練習用。
"""

import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE.parent
OUT = L / "out"
NET = "uitho-cmp-net"
APP = str(L / "app")
PY = "python:3.14-slim"


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stderr[-600:]}")
    return r.stdout.strip()


def cleanup():
    names = sh("docker", "ps", "-aq", "--filter", "name=uitho-cmp-", check=False).split()
    if names:
        sh("docker", "rm", "-f", *names, check=False)
    sh("docker", "network", "rm", NET, check=False)


def start_db(health=True):
    cmd = ["docker", "run", "-d", "--name", "uitho-cmp-db", "--network", NET, "--network-alias", "db",
           "-e", "POSTGRES_PASSWORD=practice-only"]
    if health:
        cmd += ["--health-cmd", "pg_isready -U postgres", "--health-interval", "1s", "--health-retries", "30",
                "--health-start-period", "0s", "--health-timeout", "2s"]
    sh(*cmd, "postgres:18")
    return time.time()


def app_once(name, restart=None):
    cmd = ["docker", "run", "-d", "--name", name, "--network", NET, "-v", f"{APP}:/app:ro"]
    if restart:
        cmd += ["--restart", restart]
    sh(*cmd, PY, "python", "/app/wait_db.py")


def wait_exit(name, limit=30):
    for _ in range(limit * 10):
        st = sh("docker", "inspect", "-f", "{{.State.Status}} {{.State.ExitCode}} {{.RestartCount}}", name)
        s, code, rc = st.split()
        if s == "exited":
            return int(code), int(rc)
        time.sleep(0.1)
    raise TimeoutError(name)


def depends_on_test():
    res = {}
    # 1) 待たずに起動（depends_on の短い書き方と同じ：DB のコンテナが「起動した」だけ）
    t0 = start_db()
    app_once("uitho-cmp-nowait")
    code, _ = wait_exit("uitho-cmp-nowait")
    res["no_wait"] = {"exit": code, "log": sh("docker", "logs", "uitho-cmp-nowait")}
    # 2) 健康になるまで待つ（condition: service_healthy と同じ）
    while sh("docker", "inspect", "-f", "{{.State.Health.Status}}", "uitho-cmp-db") != "healthy":
        time.sleep(0.05)
    res["healthy_after_s"] = round(time.time() - t0, 2)
    app_once("uitho-cmp-wait")
    code, _ = wait_exit("uitho-cmp-wait")
    res["after_healthy"] = {"exit": code, "log": sh("docker", "logs", "uitho-cmp-wait")}
    sh("docker", "rm", "-f", "uitho-cmp-db", "uitho-cmp-nowait", "uitho-cmp-wait")
    # 3) 待たずに起動して、失敗したらやり直す（restart: on-failure）
    t0 = start_db(health=False)
    app_once("uitho-cmp-retry", restart="on-failure:20")
    while True:
        st = sh("docker", "inspect", "-f", "{{.State.Status}} {{.State.ExitCode}} {{.RestartCount}}", "uitho-cmp-retry").split()
        if st[0] == "exited" and st[1] == "0":
            break
        time.sleep(0.1)
    res["restart_policy"] = {"restarts": int(st[2]), "done_after_s": round(time.time() - t0, 2)}
    sh("docker", "rm", "-f", "uitho-cmp-db", "uitho-cmp-retry")
    return res


CLIENT = r'''
import json, socket, sys, time, urllib.request, collections
mode = sys.argv[1]
if mode == "dns":
    print(json.dumps([sorted({a[4][0] for a in socket.getaddrinfo("app", 8000, type=socket.SOCK_STREAM)}) for _ in range(3)]
                     + [[a[4][0] for a in socket.getaddrinfo("app", 8000, type=socket.SOCK_STREAM)] for _ in range(5)]))
else:
    n, gap = int(sys.argv[2]), float(sys.argv[3])
    hosts, errs, slow = collections.Counter(), [], 0
    t0 = time.time()
    for i in range(n):
        s = time.time()
        try:
            hosts[json.load(urllib.request.urlopen("http://app:8000/", timeout=2))["host"]] += 1
        except Exception as e:
            errs.append([round(time.time() - t0, 2), e.__class__.__name__])
        if time.time() - s > 0.5:
            slow += 1
        time.sleep(gap)
    print(json.dumps({"hosts": hosts, "errors": errs, "slow": slow}))
'''


def client(*args):
    return json.loads(sh("docker", "run", "--rm", "--network", NET, PY, "python", "-c", CLIENT, *args))


def replicas_test():
    for i in (1, 2, 3):
        sh("docker", "run", "-d", "--name", f"uitho-cmp-app-{i}", "--hostname", f"app-{i}", "--network", NET,
           "--network-alias", "app", "-e", "APP_MODE=prod", "-v", f"{APP}:/app:ro", PY, "python", "/app/server.py")
    time.sleep(1.5)
    dns = client("dns")
    spread = client("http", "60", "0")
    # 1台を止めながら、0.1秒ごとに送り続ける
    p = subprocess.Popen(["docker", "run", "--rm", "--network", NET, PY, "python", "-c", CLIENT, "http", "60", "0.1"],
                         stdout=subprocess.PIPE, text=True)
    time.sleep(2.5)
    ts = time.time()
    sh("docker", "stop", "-t", "5", "uitho-cmp-app-3")
    stop_s = round(time.time() - ts, 2)
    during = json.loads(p.communicate()[0])
    return {"dns_sets": dns[:3], "dns_orders": dns[3:], "spread": spread, "stop_seconds": stop_s, "during_stop": during}


def main():
    OUT.mkdir(exist_ok=True)
    cleanup()
    try:
        sh("docker", "network", "create", NET)
        res = {"depends_on": depends_on_test(), "replicas": replicas_test()}
    finally:
        cleanup()
    (OUT / "compose.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
