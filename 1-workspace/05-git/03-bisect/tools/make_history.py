"""調べる履歴を作る：こもれびのメニュー検索の、約8か月分の開発の履歴。

    python 05-git/03-bisect/tools/make_history.py [作る場所] [--squash]

作る場所を省略すると 05-git/03-bisect/out/history（--squash なら out/history-squash）。もうあれば作り直す。
機能ごとのブランチを main にマージしていく。どこかで検索が遅くなり、ところどころ動かないコミットもある。
--squash では、同じ変更を「機能ごとに1つのコミット」にまとめて main に入れる。
"""

import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
T0 = 1782874800                                # 2026-07-01 12:00（日本時間）

BASE = '''"""メニューの検索。"""


def normalize(word):
    return word.strip().lower()


def search(items, words):
    """items（名前のリスト）から、words のどれかを含むものを、重なりなく順に返す。"""
    words = [normalize(w) for w in words]
    seen = set()
    out = []
    for name in items:
        key = normalize(name)
        if key in seen:
            continue
        if any(w in key for w in words):
            seen.add(key)
            out.append(name)
    return out
'''


def env(minute):
    when = f"{T0 + minute * 60} +0900"
    return {**os.environ, "GIT_AUTHOR_NAME": "Komorebi Dev", "GIT_AUTHOR_EMAIL": "dev@example.com",
            "GIT_COMMITTER_NAME": "Komorebi Dev", "GIT_COMMITTER_EMAIL": "dev@example.com",
            "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when,
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


class Repo:
    def __init__(self, path):
        self.path, self.minute = Path(path), 0

    def git(self, *args):
        self.minute += 7
        r = subprocess.run(["git", *args], cwd=self.path, env=env(self.minute), capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"git {' '.join(args)}: {r.stderr}")
        return r.stdout.strip()

    def write(self, name, text):
        p = self.path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def read(self, name):
        return (self.path / name).read_text()

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-qm", msg)
        return self.git("rev-parse", "HEAD")


def plan(seed=0):
    """機能のリスト：[(ブランチ名, [(メッセージ, 変更の関数名, 引数)])]。"""
    rng = random.Random(seed)
    feats = []
    topics = ["menu", "price", "docs", "points", "staff", "order", "report", "theme", "cart", "shop"]
    for i in range(36):
        t = topics[i % len(topics)]
        steps = []
        for j in range(rng.randint(2, 6)):
            steps.append((f"{t}: 変更 {i + 1}-{j + 1}", "touch", (f"{t}/part{rng.randint(1, 4)}.py", f"{i}-{j}")))
        feats.append((f"feature/{t}-{i + 1}", steps))
    # 遅くなる変更（21番目の機能の、3つ目のコミット）
    name, steps = feats[20]
    feats[20] = (name, steps[:2] + [("search: 重なりの確かめ方を見直す", "slow", ())] + steps[2:])
    # ところどころ、検索が読みこめないコミット（次のコミットで直す）
    for k in (5, 12, 27, 31):
        name, steps = feats[k]
        steps.insert(1, ("search: 書きかけ", "break", ()))
        steps.insert(2, ("search: 書きかけを直す", "fix", ()))
    return feats


def apply(repo, kind, args):
    if kind == "touch":
        path, tag = args
        old = repo.read(path) if (repo.path / path).exists() else ""
        repo.write(path, old + f"VALUE_{tag.replace('-', '_')} = {len(old) % 97}\n")
    elif kind == "slow":
        repo.write("menu_search.py", repo.read("menu_search.py").replace("seen = set()", "seen = []")
                   .replace("seen.add(key)", "seen.append(key)"))
    elif kind == "break":
        repo.write("menu_search.py", repo.read("menu_search.py") + "\ndef unfinished(:\n")
    elif kind == "fix":
        repo.write("menu_search.py", repo.read("menu_search.py").replace("\ndef unfinished(:\n", ""))


def make(path, squash=False):
    path = Path(path)
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    r = Repo(path)
    r.git("init", "-q", "-b", "main")
    r.write("menu_search.py", BASE)
    r.write("README.md", "# こもれび メニュー検索\n")
    r.commit("最初の版")
    r.git("tag", "v1.0")
    for i, (branch, steps) in enumerate(plan()):
        if squash:
            for msg, kind, args in steps:
                apply(r, kind, args)
            r.commit(f"{branch} をまとめて入れる（{len(steps)}個の変更）")
        else:
            r.git("switch", "-q", "-c", branch)
            for msg, kind, args in steps:
                apply(r, kind, args)
                r.commit(msg)
            r.git("switch", "-q", "main")
            r.git("merge", "-q", "--no-ff", "-m", f"Merge {branch}", branch)
            r.git("branch", "-q", "-d", branch)
        if i == 9:
            r.git("tag", "v1.1")
    r.git("tag", "v2.0")
    return path


if __name__ == "__main__":
    squash = "--squash" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--squash"]
    where = Path(args[0]) if args else HERE.parent / "out" / ("history-squash" if squash else "history")
    make(where, squash)
    n = subprocess.run(["git", "-C", str(where), "rev-list", "--count", "HEAD"], capture_output=True, text=True).stdout.strip()
    print(f"作りました：{where}（コミット {n} 個。v1.0 は速く、v2.0 は遅い）")
