"""練習の場を作る：署名の鍵（作りもの）・共有のリポジトリ（server.git）・アリスとマロリーのクローン。

    python 05-git/04-release/tools/setup.py [作る場所]      # 省略すると 05-git/04-release/out/lab

共有のリポジトリの hooks/pre-receive は、05-git/04-release/rules.py（あなたが作る）を呼ぶ。
鍵はこの練習のためだけに作るもので、ほかには使いません。
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE.parent / "rules.py"
T0 = 1798178400


def base_env(minute=0):
    when = f"{T0 + minute * 60} +0900"
    return {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}


def run(cwd, *args, env=None, check=True):
    r = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, env=env or base_env())
    if check and r.returncode:
        raise SystemExit(f"{' '.join(args)}: {r.stderr}")
    return r


def keygen(keys, name):
    run(keys, "ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", str(keys / name))
    return (keys / f"{name}.pub").read_text().strip()


def clone(server, dest, name, mail, key):
    run(server.parent, "git", "clone", "-q", str(server), str(dest))
    for k, v in [("user.name", name), ("user.email", mail), ("gpg.format", "ssh"),
                 ("user.signingkey", str(key)), ("commit.gpgsign", "true"), ("tag.gpgsign", "false")]:
        run(dest, "git", "config", k, v)


def install_hook(server, rules=RULES):
    hook = server / "hooks" / "pre-receive"
    hook.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{rules}"\n')
    hook.chmod(0o755)


def make(base, rules=RULES):
    base = Path(base)
    if base.exists():
        shutil.rmtree(base)
    keys = base / "keys"
    keys.mkdir(parents=True)
    pubs = {n: keygen(keys, n) for n in ("alice", "bob", "mallory")}
    allowed = keys / "allowed_signers"
    allowed.write_text("".join(f'{n}@example.com namespaces="git" {pubs[n]}\n' for n in ("alice", "bob")))
    server = base / "server.git"
    run(base, "git", "init", "-q", "--bare", "-b", "main", str(server))
    run(server, "git", "config", "rules.allowedSigners", str(allowed))
    alice, mallory = base / "alice", base / "mallory"
    clone(server, alice, "Alice", "alice@example.com", keys / "alice")
    (alice / "menu.py").write_text("def search(items, word):\n    return [x for x in items if word in x]\n")
    run(alice, "git", "add", "-A")
    run(alice, "git", "commit", "-qm", "feat: メニューの検索", env=base_env(0))
    (alice / "menu.py").write_text("def search(items, word):\n    if not word:\n        return []\n    return [x for x in items if word in x]\n")
    run(alice, "git", "commit", "-qam", "fix: 空の言葉で全部を返していた", env=base_env(10))
    run(alice, "git", "tag", "v1.0.0")
    run(alice, "git", "push", "-q", "origin", "main", "--tags")
    install_hook(server, rules)
    clone(server, mallory, "Alice", "alice@example.com", keys / "mallory")   # アリスの名前をかたる
    return {"base": base, "server": server, "alice": alice, "mallory": mallory, "keys": keys, "allowed": allowed}


if __name__ == "__main__":
    where = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "out" / "lab"
    p = make(where)
    print(f"作りました：{where}")
    for k in ("server", "alice", "mallory", "allowed"):
        print(f"  {k:<8} {p[k]}")
