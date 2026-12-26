"""07章で使う PostgreSQL（Docker のコンテナ）を動かす小さな道具。

    python 07-db/pg.py start            # コンテナを起動（なければ作る）。ポートは外に開けない
    python 07-db/pg.py psql             # psql をつなぐ（終わるときは \\q）
    python 07-db/pg.py run file.sql     # SQL のファイルを流す
    python 07-db/pg.py stop             # コンテナを止めて消す（データも消える）

ほかのプログラムからは `from pg import sql` で `sql("select 1")` のように使う。
コンテナの名前は uitho-pg、イメージは postgres:18。パスワードは使わない（コンテナの中からだけつなぐ）。
"""

import subprocess
import sys
import time
from pathlib import Path

NAME = "uitho-pg"
IMAGE = "postgres:18"
DB = "komorebi"


def docker(*args, check=True, input=None):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, input=input)
    if check and r.returncode:
        raise RuntimeError(f"docker {' '.join(args[:3])}…: {r.stderr.strip()}")
    return r


def running():
    r = docker("inspect", "-f", "{{.State.Running}}", NAME, check=False)
    return r.returncode == 0 and r.stdout.strip() == "true"


def start():
    if running():
        return
    if docker("inspect", NAME, check=False).returncode == 0:
        docker("start", NAME)
    else:
        docker("run", "-d", "--name", NAME, "--shm-size=256m",
               "-e", "POSTGRES_HOST_AUTH_METHOD=trust", "-e", f"POSTGRES_DB={DB}", IMAGE)
    for _ in range(60):
        if docker("exec", NAME, "pg_isready", "-U", "postgres", "-d", DB, check=False).returncode == 0:
            if docker("exec", NAME, "psql", "-U", "postgres", "-d", DB, "-c", "select 1", check=False).returncode == 0:
                return
        time.sleep(0.5)
    raise RuntimeError("PostgreSQL が起動しませんでした（docker logs uitho-pg で確かめる）")


def sql(text, db=DB, fields=False):
    """SQL を流して、結果の文字列（列はタブ区切り、見出しなし）を返す。エラーなら RuntimeError。"""
    args = ["exec", "-i", NAME, "psql", "-U", "postgres", "-d", db, "-X", "-q", "-v", "ON_ERROR_STOP=1",
            "-A", "-t", "-F", "\t"]
    r = docker(*args, check=False, input=text)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip()


def stop():
    docker("rm", "-f", NAME, check=False)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "start"
    if cmd == "start":
        start()
        print(f"{NAME}（{IMAGE}）が動いています。データベース：{DB}")
    elif cmd == "psql":
        start()
        sys.exit(subprocess.call(["docker", "exec", "-it", NAME, "psql", "-U", "postgres", "-d", DB]))
    elif cmd == "run":
        start()
        print(sql(Path(sys.argv[2]).read_text()))
    elif cmd == "stop":
        stop()
        print(f"{NAME} を消しました")
    else:
        sys.exit(__doc__)
