"""コンテナの中で動かす実験（exp_oauth.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import shutil
import subprocess
import sys
import time

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/web/A01-WEB-004"


def sh(cmd):
    return subprocess.run(cmd, shell=True, cwd=WS, capture_output=True, text=True).stdout


def idp(args, port=9000):
    p = subprocess.Popen(f"exec python3 tools/idp.py {port} {args}", shell=True, cwd=WS,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    line = p.stdout.readline()
    return p, line.strip()


def stop(p):
    p.terminate()
    p.wait()
    time.sleep(0.3)


def attack(name, port=9000):
    return json.loads(sh(f"python3 tools/attack.py {port} {name}").strip().splitlines()[-1])["result"]


def main():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/06-web/04-oauth", WS)
    for f in ("oauthclient.py", "idtoken.py"):
        shutil.copy(f"{SOL}/{f}", WS)
    out = {"keygen": []}
    p, line = idp("")
    out["keygen"].append(line)
    out["flow"] = sh("python3 tools/flow.py 9000 --refresh --revoke")
    out["csrf_pkce"] = attack("csrf")["pkce"]
    out["intercept_pkce"] = attack("intercept")["pkce"]
    out["refresh_rotation"] = attack("refresh")
    out["forge"] = attack("forge")
    out["redirect_strict"] = attack("redirect")
    stop(p)
    p, line = idp("--no-pkce --loose-redirect --no-rotation")
    out["keygen"].append(line)
    ic = attack("intercept")
    out["intercept_no_pkce_server"] = ic
    out["csrf_no_pkce"] = attack("csrf")["no_pkce"]
    out["refresh_no_rotation"] = attack("refresh")
    out["redirect_loose"] = attack("redirect")
    stop(p)
    sys.path.insert(0, WS)
    import idtoken  # noqa: E402
    import urllib.request
    p, line = idp("")
    out["keygen"].append(line)
    keys = json.loads(urllib.request.urlopen("http://127.0.0.1:9000/jwks").read())
    f = json.loads(sh("python3 -c \"import sys;sys.path.insert(0,'tools');sys.path.insert(0,'.');"
                      "import attack,json;c=attack.conf('http://127.0.0.1:9000');f=attack.start(c,'alice');"
                      "s,t=attack.post(c['token_endpoint'],attack.oc.token_request(attack.naive_code(f['location']),"
                      "attack.REDIRECT,attack.CLIENT,f['verifier']));print(json.dumps([t['id_token'],f['nonce']]))\""))
    t0 = time.perf_counter()
    for _ in range(200):
        idtoken.verify(f[0], keys, "http://127.0.0.1:9000", "shop-app", f[1], time.time())
    out["verify_ms"] = round((time.perf_counter() - t0) / 200 * 1000, 3)
    stop(p)
    for _ in range(2):
        p, line = idp("")
        out["keygen"].append(line)
        stop(p)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
