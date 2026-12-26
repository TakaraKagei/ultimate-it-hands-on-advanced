"""コンテナの中で動かす実験（exp_api.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/web/A01-WEB-003"


def sh(cmd):
    return subprocess.run(cmd, shell=True, cwd=WS, capture_output=True, text=True).stdout


def last_json(out):
    return json.loads(out.strip().splitlines()[-1])


def server(args):
    p = subprocess.Popen(f"exec python3 tools/orders_server.py 9000 {args}", shell=True, cwd=WS,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    return p


def stop(p):
    p.terminate()
    p.wait()
    time.sleep(0.3)


def post(body, key=None):
    hd = {"Content-Type": "application/json"}
    if key:
        hd["Idempotency-Key"] = key
    req = urllib.request.Request("http://127.0.0.1:9000/v1/orders", data=body, headers=hd, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, dict(r.headers.items()), json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()), json.loads(e.read())


def main():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/06-web/03-api", WS)
    for f in ("paging.py", "idem.py"):
        shutil.copy(f"{SOL}/{f}", WS)
    out = {"deep": last_json(sh("python3 tools/deep_page.py"))}

    retry = {"nokey": [], "key": []}
    for _ in range(3):
        p = server("--drop 0.2")
        retry["nokey"].append(last_json(sh("python3 tools/register.py 9000 200")))
        stop(p)
        p = server("--idem --drop 0.2")
        retry["key"].append(last_json(sh("python3 tools/register.py 9000 200 --key")))
        stop(p)
    out["retry"] = retry

    pages = {"offset": [], "cursor": []}
    for _ in range(3):
        for mode in ("offset", "cursor"):
            p = server("--seed 2000 --feed 10 --cancel 5")
            pages[mode].append(last_json(sh(f"python3 tools/pager.py 9000 {mode}")))
            stop(p)
    p = server("--seed 2000")
    pages["quiet"] = [last_json(sh(f"python3 tools/pager.py 9000 {m}")) for m in ("offset", "cursor")]
    stop(p)
    out["pages"] = pages

    p = server("--idem")
    body = json.dumps({"ref": "X1", "store": "store007", "items": [{"name": "coffee", "qty": 2, "price": 450}]}).encode()
    res = {}

    def first():
        res["first"] = post(body, "k-1")
    t = threading.Thread(target=first)
    t.start()
    time.sleep(0.01)
    res["while_running"] = post(body, "k-1")
    t.join()
    res["replay"] = post(json.dumps(json.loads(body), indent=2).encode(), "k-1")
    res["other_body"] = post(body.replace(b'"qty": 2', b'"qty": 3'), "k-1")
    res["no_key"] = post(body)
    res["bad_json"] = post(b"{oops", "k-2")
    stop(p)
    out["idem"] = {k: {"status": v[0], "type": v[1].get("Content-Type"),
                       "replayed": v[1].get("Idempotent-Replayed"), "body": v[2]} for k, v in res.items()}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
