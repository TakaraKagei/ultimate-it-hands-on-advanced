"""コンテナの中で動かす実験（exp_cache.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import shutil
import subprocess
import sys
import time
import urllib.request

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/web/A01-WEB-002"


def sh(cmd):
    return subprocess.run(cmd, shell=True, cwd=WS, capture_output=True, text=True).stdout


def bg(cmd):
    return subprocess.Popen(f"exec {cmd}", shell=True, cwd=WS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def setup():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/06-web/02-cache", WS)
    for f in ("cachepolicy.py", "edgecache.py"):
        shutil.copy(f"{SOL}/{f}", WS)


def get(port, path, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=headers or {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return dict(r.headers.items()), r.read()


def run(name, policy, edge=True, versioned=False, secs=30):
    procs = [bg(f"python3 tools/origin.py 9000 {policy} --delay 100 --period 10")]
    if edge:
        procs.append(bg("python3 tools/edge.py 8000 9000"))
    time.sleep(1.0)
    port = 8000 if edge else 9000
    out = sh(f"python3 tools/stores.py {port} 9000 20 {secs}" + (" --versioned" if versioned else ""))
    res = json.loads(out.strip().splitlines()[-1])
    for p in procs:
        p.terminate()
        p.wait()
    time.sleep(0.5)
    return res


def leak():
    procs = [bg("python3 tools/origin.py 9000 review/policy_yamada.json --delay 100"),
             bg("python3 tools/edge.py 8000 9000")]
    time.sleep(1.0)
    rows = []
    for user in ("yamada", "kitamura", "sato"):
        hd, body = get(8000, "/api/me", {"X-User": user})
        rows.append({"asked": user, "got": json.loads(body)["user"], "x_cache": hd.get("X-Cache"), "age": hd.get("Age")})
    for p in procs:
        p.terminate()
        p.wait()
    time.sleep(0.5)
    procs = [bg("python3 tools/origin.py 9000 policies/swr.json --delay 100"), bg("python3 tools/edge.py 8000 9000")]
    time.sleep(1.0)
    fixed = []
    for user in ("yamada", "kitamura"):
        hd, body = get(8000, "/api/me", {"X-User": user})
        fixed.append({"asked": user, "got": json.loads(body)["user"], "x_cache": hd.get("X-Cache")})
    for p in procs:
        p.terminate()
        p.wait()
    return {"yamada": rows, "fixed": fixed}


def main():
    setup()
    out = {
        "direct": run("direct", "policies/none.json", edge=False),
        "none": run("none", "policies/none.json"),
        "nocache": run("nocache", "policies/nocache.json"),
        "maxage": run("maxage", "policies/maxage.json"),
        "swr": run("swr", "policies/swr.json", versioned=True),
        "yamada": run("yamada", "review/policy_yamada.json"),
        "leak": leak(),
    }
    out["peek"] = sh("sh tools/peek.sh https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js")
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
