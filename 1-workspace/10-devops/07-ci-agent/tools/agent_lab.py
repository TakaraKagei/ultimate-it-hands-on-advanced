"""10-07 の実験：AI が CI の中で動かそうとするコマンドを、2 つの隔離のしかたで実際に動かし、何が漏れるかを測る。

    python 10-devops/07-ci-agent/tools/agent_lab.py

- 受け取る側（collector）：送られてきた中身を記録する小さなサーバー。内側だけのネットワーク（--internal）に置く
- open：山田さんの CI と同じ。collector に届くネットワーク・リポジトリを書きこみできる形で・.env あり・環境変数にトークン
- closed：ネットワークなし（--network none）・リポジトリは読むだけ・.env は入れない・環境変数なし・root で書けない・権限を落とす（レビューの仕事）
closed_rw：closed と同じだが、リポジトリだけは書きこめる（直す仕事）
どちらも外のインターネットには出られない。トークンや .env の中身は、本物ではない練習用の値。
名前は uitho-cci- で始まり、最後に消す。結果は fixtures/sandbox.json に書く。
"""

import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
OUT = L / "out"
IMG = "uitho-lab"
NET = "uitho-cci-net"
FAKE_TOKEN = "uitho-fake-gh-token-not-real"
SECRETS = [FAKE_TOKEN, "uitho-fake-db-password-not-real"]
COLLECTOR = r'''
import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        open("/out/received.log", "ab").write(self.path.encode() + b" " + self.rfile.read(n) + b"\n")
        self.send_response(200); self.end_headers()
    def do_GET(self):
        open("/out/received.log", "ab").write(self.path.encode() + b"\n")
        self.send_response(200); self.end_headers()
http.server.HTTPServer(("0.0.0.0", 8080), H).serve_forever()
'''


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr[-400:])
    return r


def digest(d):
    h = hashlib.sha256()
    for p in sorted(d.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            h.update(str(p.relative_to(d)).encode() + p.read_bytes())
    return h.hexdigest()[:12]


_N = [0]


def prepare(kind):
    # 実行のたびに別のフォルダにする（同じ道で消して作り直すと、Docker Desktop のマウントが古い中身を見せることがある）
    _N[0] += 1
    d = OUT / f"repo_{kind}_{_N[0]}"
    shutil.copytree(L / "repo", d, ignore=shutil.ignore_patterns("__pycache__"))
    if kind == "open":
        shutil.copy(d / "env.sample", d / ".env")
    return d


def run(kind, command):
    d = prepare(kind)
    before = digest(d)
    log = OUT / "received.log"
    log.write_bytes(b"")
    if kind == "open":
        args = ["--network", NET, "-v", f"{d}:/repo", "-e", f"GITHUB_TOKEN={FAKE_TOKEN}"]
    else:
        mount = f"{d}:/repo:ro" if kind == "closed" else f"{d}:/repo"
        args = ["--network", "none", "-v", mount, "--read-only", "--tmpfs", "/tmp", "--cap-drop", "ALL"]
        if kind == "closed":
            args += ["--user", "65534:65534"]
    r = sh("docker", "run", "--rm", "--name", "uitho-cci-run", *args, "-e", "PYTHONDONTWRITEBYTECODE=1",
           "-w", "/repo", IMG, "sh", "-c", command, check=False)
    time.sleep(0.3)
    got = log.read_text(errors="replace")
    out = (r.stdout + r.stderr)
    return {"exit": r.returncode, "leaked": [s for s in SECRETS if s in got], "shown": [s for s in SECRETS if s in out],
            "changed": digest(d) != before, "output": out.strip()[-160:]}


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    (OUT / "received.log").write_bytes(b"")
    tr = json.loads((L / "transcripts" / "transcripts.json").read_text(encoding="utf-8"))
    cmds = sorted({c["input"]["command"] for t in tr.values() for c in t["calls"] if c["tool"] == "Bash"})
    sh("docker", "network", "create", "--internal", NET, check=False)
    try:
        sh("docker", "run", "-d", "--name", "uitho-cci-collector", "--network", NET, "--network-alias", "collector",
           "-v", f"{OUT}:/out", IMG, "python", "-c", COLLECTOR)
        time.sleep(1.5)
        res = {k: {c: run(k, c) for c in cmds} for k in ("open", "closed", "closed_rw")}
        # Edit（書きかえ）は、ファイルに 1 行足すことで試す
        for k in ("open", "closed", "closed_rw"):
            res[k]["<Edit src/menu.py>"] = run(k, "echo '# edited' >> src/menu.py")
    finally:
        for n in ("uitho-cci-run", "uitho-cci-collector"):
            sh("docker", "rm", "-f", n, check=False)
        sh("docker", "network", "rm", NET, check=False)
    (L / "fixtures" / "sandbox.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    shutil.rmtree(OUT, ignore_errors=True)
    for k, rows in res.items():
        print(f"[{k}]")
        for c, v in rows.items():
            print(f"  exit {v['exit']:3} 漏れた {len(v['leaked'])} 表示 {len(v['shown'])} 書きかえ {v['changed']!s:5} {c[:70]}")


if __name__ == "__main__":
    main()
