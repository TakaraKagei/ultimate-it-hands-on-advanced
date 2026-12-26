"""10-03 の実験：本物の RSA の署名を付けたトークンを発行し、受け取る側が openssl で署名を確かめる。

    python 10-devops/03-oidc/tools/oidc_lab.py

発行者（idp）・受け取る側（sts）・CI のジョブのかわり（job）のコンテナを、ポートを開けずに動かす。
結果（トークン・公開鍵・openssl の判定）を fixtures/tokens.json に書く。使うのは手元の python:3.14-slim だけ。
"""

import json
import subprocess
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
NET = "uitho-oidc-net"
PY = "python:3.14-slim"
CASES = ["main", "env_prod", "feature", "other_repo", "expired", "leeway", "not_yet", "wrong_aud", "fake_iss",
         "rotated_k2", "unknown_key", "tampered", "alg_none", "hs256_confusion"]

JOB = r'''
import json, sys, urllib.request
IDP, STS = "http://uitho-oidc-idp:8000", "http://uitho-oidc-sts:8000"
out = {"jwks": json.load(urllib.request.urlopen(IDP + "/jwks")), "k1_pem": urllib.request.urlopen(IDP + "/pem/k1").read().decode(),
       "config": json.load(urllib.request.urlopen(IDP + "/.well-known/openid-configuration")), "cases": {}}
for c in sys.argv[1:]:
    tok = json.load(urllib.request.urlopen(f"{IDP}/token?case={c}"))["value"]
    res = json.load(urllib.request.urlopen(urllib.request.Request(STS + "/exchange", data=tok.encode(), method="POST")))
    out["cases"][c] = {"token": tok, "sts": res}
print(json.dumps(out))
'''


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr[-500:])
    return r.stdout.strip()


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "name=uitho-oidc-", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)
    sh("docker", "network", "rm", NET, check=False)


def main():
    cleanup()
    try:
        sh("docker", "network", "create", NET)
        for name in ("idp", "sts"):
            sh("docker", "run", "-d", "--name", f"uitho-oidc-{name}", "--network", NET, "-v", f"{L / 'app'}:/app:ro",
               PY, "python", f"/app/{name}.py")
        time.sleep(4)
        out = json.loads(sh("docker", "run", "--rm", "--name", "uitho-oidc-job", "--network", NET, PY, "python", "-c", JOB, *CASES))
    finally:
        cleanup()
    out["now"] = 1798250400
    (L / "fixtures" / "tokens.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    for c, v in out["cases"].items():
        print(f"{c:16} 署名（openssl）：{v['sts']['signature']}")


if __name__ == "__main__":
    main()
