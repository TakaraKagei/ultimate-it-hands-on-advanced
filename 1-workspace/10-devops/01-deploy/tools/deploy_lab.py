"""10-01 の実験：nginx の前で、ブルーグリーンとカナリアのデプロイを本当に行い、お客さんが受けた失敗を数える。

    python 10-devops/01-deploy/tools/deploy_lab.py

- blue（v1）2台・green（v2）2台を動かし、nginx の split_clients で、お客さんの ID のハッシュで振り分ける
- 設定を書きかえて nginx -s reload で切りかえる
使うのは手元の nginx:latest と python:3.14-slim だけ。ポートは開けない。名前は uitho-dep- で始まり、最後に消す。
"""

import json
import subprocess
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
NET = "uitho-dep-net"
PY = "python:3.14-slim"
CFG = L / "out" / "cfg"


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr[-500:])
    return r.stdout.strip()


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "name=uitho-dep-", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)
    sh("docker", "network", "rm", NET, check=False)


def conf(green_pct):
    split = "    * blue;" if green_pct == 0 else ("    * green;" if green_pct >= 100 else f"    {green_pct}% green;\n    * blue;")
    return f"""pid /tmp/nginx.pid;
events {{}}
http {{
  access_log off;
  upstream blue  {{ server uitho-dep-blue-1:8000; server uitho-dep-blue-2:8000; keepalive 16; }}
  upstream green {{ server uitho-dep-green-1:8000; server uitho-dep-green-2:8000; keepalive 16; }}
  split_clients "${{http_x_user}}" $pool {{
{split}
  }}
  server {{
    listen 80;
    location / {{
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_next_upstream off;
      proxy_pass http://$pool;
    }}
  }}
}}
"""


def set_split(pct):
    (CFG / "nginx.conf").write_text(conf(pct))
    sh("docker", "exec", "uitho-dep-lb", "nginx", "-c", "/cfg/nginx.conf", "-s", "reload")


def green(env):
    for i in (1, 2):
        sh("docker", "rm", "-f", f"uitho-dep-green-{i}", check=False)
        sh("docker", "run", "-d", "--name", f"uitho-dep-green-{i}", "--network", NET, "-v", f"{L / 'app'}:/app:ro",
           *sum([["-e", f"{k}={v}"] for k, v in env.items()], []), PY, "python", "/app/server.py")
    time.sleep(1.5)


CLIENT = r'''
import json, random, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
dur, gap, seed = float(sys.argv[1]), 0.01, int(sys.argv[2])
rnd = random.Random(seed)
users = [f"u{rnd.randrange(5000):04d}" for _ in range(int(dur / gap))]
def one(i):
    t = time.time()
    req = urllib.request.Request("http://uitho-dep-lb/order", headers={"X-User": users[i]})
    try:
        r = urllib.request.urlopen(req, timeout=3); r.read(); st, v = r.status, r.headers.get("X-Version")
    except urllib.error.HTTPError as e:
        st, v = e.code, e.headers.get("X-Version")
    except Exception:
        st, v = 0, None
    return [round(t, 3), users[i], v, st, round((time.time() - t) * 1000, 1)]
t0, futs = time.time(), []
with ThreadPoolExecutor(32) as ex:
    for i in range(len(users)):
        time.sleep(max(0, t0 + i * gap - time.time()))
        futs.append(ex.submit(one, i))
print(json.dumps([f.result() for f in futs]))
'''


def client(dur, seed):
    return subprocess.Popen(["docker", "run", "--rm", "--network", NET, PY, "python", "-c", CLIENT, str(dur), str(seed)],
                            stdout=subprocess.PIPE, text=True)


def run(dur, seed, actions=()):
    """dur 秒、要求を流す。actions は [(秒, 緑の割合)]：要求を流し始めて約 1.2 秒後を 0 として、その時刻に設定を切りかえる。"""
    p = client(dur, seed)
    time.sleep(1.2)
    t0 = time.time()
    for at, pct in actions:
        time.sleep(max(0, t0 + at - time.time()))
        set_split(pct)
    return json.loads(p.communicate()[0])


def main():
    cleanup()
    CFG.mkdir(parents=True, exist_ok=True)
    res = {}
    try:
        sh("docker", "network", "create", NET)
        for i in (1, 2):
            sh("docker", "run", "-d", "--name", f"uitho-dep-blue-{i}", "--network", NET, "-v", f"{L / 'app'}:/app:ro",
               "-e", "VERSION=v1", PY, "python", "/app/server.py")
        green({"VERSION": "v2"})
        (CFG / "nginx.conf").write_text(conf(10))
        sh("docker", "run", "-d", "--name", "uitho-dep-lb", "--network", NET, "-v", f"{CFG}:/cfg", "nginx:latest",
           "nginx", "-c", "/cfg/nginx.conf", "-g", "daemon off;")
        time.sleep(1.5)
        # 1. 振り分けの確かめ：u0000〜u1999 を 1 回ずつ
        res["split10"] = json.loads(sh("docker", "run", "--rm", "--network", NET, PY, "python", "-c",
                                       "import json,urllib.request as u\n"
                                       "print(json.dumps({f'u{i:04d}': u.urlopen(u.Request('http://uitho-dep-lb/', headers={'X-User': f'u{i:04d}'})).headers['X-Version'] for i in range(2000)}))"))
        # 2. ブルーグリーン：健康な v2 へ一気に切りかえ、すぐ戻す
        set_split(0)
        res["bluegreen"] = run(12, 1, [(4, 100), (8, 0)])
        # 3. カナリア：v2 は 8% 失敗する。5% → 25% → 50% → 100%（各 8 秒）
        green({"VERSION": "v2", "ERROR_RATE": "0.08"})
        set_split(0)
        res["canary_bad"] = run(34, 2, [(1, 5), (9, 25), (17, 50), (25, 100)])
        # 4. 一気に：同じ v2 を、最初から 100%
        set_split(0)
        res["bigbang_bad"] = run(10, 3, [(1, 100)])
        # 5. 遅くなる v2（+60 ms）を 10% で
        green({"VERSION": "v2", "EXTRA_MS": "60"})
        set_split(10)
        res["canary_slow"] = run(10, 4)
    finally:
        cleanup()
    plans = {"bluegreen": [(4, 100), (8, 0)], "canary_bad": [(1, 5), (9, 25), (17, 50), (25, 100)], "bigbang_bad": [(1, 100)],
             "canary_slow": [(0, 10)]}
    out = {"split10": res["split10"], "runs": {}}
    for k, plan in plans.items():
        t0 = res[k][0][0]
        out["runs"][k] = {"plan": plan, "rows": [[round(r[0] - t0, 3)] + r[1:] for r in res[k]]}
    (L / "out" / "deploy_log.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
    for k, v in res.items():
        if k == "split10":
            print(k, sum(x == "v2" for x in v.values()), "/", len(v), "人が v2")
        else:
            n = len(v)
            bad = sum(r[3] != 200 for r in v)
            print(k, n, "件の要求のうち失敗", bad, "件", {ver: sum(r[2] == ver for r in v) for ver in ("v1", "v2", None)})


if __name__ == "__main__":
    main()
