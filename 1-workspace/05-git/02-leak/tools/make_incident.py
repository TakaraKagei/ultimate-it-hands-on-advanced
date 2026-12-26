"""事故の場面を作る：共有のリポジトリ（origin.git）と、山田さん・ボブさんの手元のクローン。

    python 05-git/02-leak/tools/make_incident.py [作る場所]      # 省略すると 05-git/02-leak/out/incident

作る場所が、もうあれば消して作り直す。鍵はこの教材のための作りものです（どこにも使えません）。
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
T0 = 1798178400                              # 2026-12-25 15:00（日本時間）

LIVE_KEY = "kmr_live_" + hashlib.sha256(b"uitho-demo-live").hexdigest()[:32]
NEW_KEY = "kmr_live_" + hashlib.sha256(b"uitho-demo-rotated").hexdigest()[:32]
DB_PASSWORD = "Tq8vL2pXz9mK4wRb"
DEPLOY_KEY = "\n".join(["-----BEGIN " + "OPENSSH PRIVATE KEY-----",
                        "b3BlbnNzaC1rZXktdjEAAAAA" + hashlib.sha256(b"uitho-demo-deploy").hexdigest(),
                        "-----END " + "OPENSSH PRIVATE KEY-----", ""])


def env(who, minute):
    name, mail = {"yamada": ("Yamada", "yamada@example.com"), "bob": ("Bob", "bob@example.com")}[who]
    when = f"{T0 + minute * 60} +0900"
    return {**os.environ, "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": mail, "GIT_COMMITTER_NAME": name,
            "GIT_COMMITTER_EMAIL": mail, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def git(cwd, who, minute, *args):
    r = subprocess.run(["git", *args], cwd=cwd, env=env(who, minute), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()


def write(repo, files):
    for name, text in files.items():
        p = Path(repo) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def make(base):
    base = Path(base)
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    origin, yamada, bob = base / "origin.git", base / "yamada", base / "bob"
    git(base, "yamada", 0, "init", "-q", "--bare", "-b", "main", str(origin))
    git(base, "yamada", 0, "clone", "-q", str(origin), str(yamada))
    y = lambda m, *a: git(yamada, "yamada", m, *a)  # noqa: E731

    write(yamada, {"README.md": "# こもれび 会員アプリ\n", "app.py": "print('こもれび')\n"})
    y(0, "add", "-A"); y(0, "commit", "-qm", "最初の版")
    write(yamada, {"config.py": f'DB_HOST = "db.internal"\nDB_PASSWORD = "{DB_PASSWORD}"\n'})
    y(10, "add", "-A"); y(10, "commit", "-qm", "データベースの設定")
    write(yamada, {"config.py": 'import os\n\nDB_HOST = "db.internal"\nDB_PASSWORD = os.environ["DB_PASSWORD"]\n'})
    y(20, "add", "-A"); y(20, "commit", "-qm", "パスワードは環境変数から読む")
    y(21, "tag", "v1.0")
    y(22, "push", "-q", "origin", "main", "--tags")

    git(base, "bob", 30, "clone", "-q", str(origin), str(bob))
    write(yamada, {".env": f"PAY_API_KEY={LIVE_KEY}\n",
                   "deploy/id_deploy": DEPLOY_KEY,
                   "pay.py": 'import os\n\nKEY = os.environ["PAY_API_KEY"]\n'})
    y(60, "add", "-A"); y(60, "commit", "-qm", "決済をつなぐ")
    y(61, "push", "-q", "origin", "main")
    y(62, "switch", "-q", "-c", "feature/menu")
    write(yamada, {"menu.py": "MENU = ['coffee', 'latte']\n"})
    y(70, "add", "-A"); y(70, "commit", "-qm", "メニューの画面")
    y(71, "push", "-q", "-u", "origin", "feature/menu")
    y(72, "switch", "-q", "main")

    b = lambda m, *a: git(bob, "bob", m, *a)  # noqa: E731
    b(80, "pull", "-q", "--no-rebase")
    write(bob, {"points.py": "def earn(total):\n    return total // 100\n"})
    b(90, "add", "-A"); b(90, "commit", "-qm", "ポイントの計算")      # まだ push していない

    pushed = T0 + 61 * 60
    keys = {"keys": [{"key": LIVE_KEY, "status": "active", "owner": "こもれび本番"}],
            "usage": [
                {"at": pushed - 3600 * 5, "key": LIVE_KEY, "from": "203.0.113.10", "what": "支払い 1,280円（店のサーバー）"},
                {"at": pushed - 600, "key": LIVE_KEY, "from": "203.0.113.10", "what": "支払い 940円（店のサーバー）"},
                {"at": pushed + 6 * 60, "key": LIVE_KEY, "from": "198.51.100.77", "what": "残高の照会（知らない場所）"},
                {"at": pushed + 9 * 60, "key": LIVE_KEY, "from": "198.51.100.77", "what": "返金 30,000円 を試した（知らない場所）"},
            ]}
    (base / "keys.json").write_text(json.dumps(keys, ensure_ascii=False, indent=1) + "\n")
    return {"origin": origin, "yamada": yamada, "bob": bob, "keys": base / "keys.json"}


if __name__ == "__main__":
    where = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "out" / "incident"
    p = make(where)
    print(f"作りました：{where}")
    for k in ("origin", "yamada", "bob"):
        print(f"  {k:<7} {p[k]}")
    print("  鍵のサービスの記録：", p["keys"])
