"""09-05 の実験：費用を決める「量」を測る。
1. 同じメニュー（JSON）と写真を、設定を変えた nginx から取り、1回あたりに外へ出るバイト数を比べる
   （圧縮なし・圧縮あり・2回目以降は「変わっていない」の返事だけ）
2. 注文の API のログを、INFO と DEBUG で書き、1件あたりのバイト数を比べる

    python 09-cloud/05-cost/tools/cost_lab.py

使うのは手元の nginx:latest・uitho-lab・python:3.14-slim だけ。ポートは開けない。名前は uitho-cost- で始まり、最後に消す。
"""

import json
import subprocess
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
APP = L / "app"
NET = "uitho-cost-net"
N = 50


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr[-400:])
    return r.stdout.strip()


def cleanup():
    ids = sh("docker", "ps", "-aq", "--filter", "name=uitho-cost-", check=False).split()
    if ids:
        sh("docker", "rm", "-f", *ids, check=False)
    sh("docker", "network", "rm", NET, check=False)


CLIENT = r'''
for f in menu.json photo.bin; do
  # 1回目：ふつうに取る（2つめの引数は Accept-Encoding）
  for i in $(seq N); do
    curl -s -o /dev/null -H "Accept-Encoding: $1" -w "%{size_download} %{size_header} %{http_code}\n" http://uitho-cost-web/$f
  done | awk -v f=$f -v k=first '{d+=$1; h+=$2; n++; c=$3} END {print f, k, d/n, h/n, c}'
  # 2回目以降：前に受け取った ETag を付けて「変わった？」と聞く
  etag=$(curl -s -o /dev/null -D - -H "Accept-Encoding: $1" http://uitho-cost-web/$f | tr -d '\r' | awk -F': ' 'tolower($1)=="etag"{print $2}')
  if [ -n "$etag" ]; then
    for i in $(seq N); do
      curl -s -o /dev/null -H "Accept-Encoding: $1" -H "If-None-Match: $etag" -w "%{size_download} %{size_header} %{http_code}\n" http://uitho-cost-web/$f
    done | awk -v f=$f -v k=revalidate '{d+=$1; h+=$2; n++; c=$3} END {print f, k, d/n, h/n, c}'
  fi
done
'''.replace("N)", f"{N})")


def measure(conf, enc):
    sh("docker", "run", "-d", "--name", "uitho-cost-web", "--network", NET, "-v", f"{APP / conf}:/etc/nginx/nginx.conf:ro",
       "-v", f"{APP / 'site'}:/site:ro", "nginx:latest")
    time.sleep(1.5)
    out = sh("docker", "run", "--rm", "--network", NET, "uitho-lab", "sh", "-c", CLIENT, "sh", enc)
    sh("docker", "rm", "-f", "uitho-cost-web")
    rows = {}
    for line in out.splitlines():
        f, kind, body, head, code = line.split()
        rows[f"{f}/{kind}"] = {"body": round(float(body)), "header": round(float(head)), "status": int(code)}
    return rows


def main():
    cleanup()
    res = {"requests_each": N}
    try:
        sh("docker", "network", "create", NET)
        res["plain"] = measure("nginx-plain.conf", "identity")
        res["tuned"] = measure("nginx-tuned.conf", "gzip")
        out = L / "out"
        out.mkdir(exist_ok=True)
        sh("docker", "run", "--rm", "--name", "uitho-cost-log", "-v", f"{APP}:/app:ro", "-v", f"{out}:/out",
           "python:3.14-slim", "python", "/app/logger.py", "10000")
        res["log_bytes_per_request"] = {lv: round((out / f"app-{lv}.log").stat().st_size / 10000, 1) for lv in ("INFO", "DEBUG")}
    finally:
        cleanup()
    (L / "out" / "cost.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
