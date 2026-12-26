"""同じフォルダを、本物の git とあなたの minigit でコミットして、ID が同じかを比べる。

    python 05-git/01-internals/tools/compare_with_git.py
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import minigit  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "Komorebi", "GIT_AUTHOR_EMAIL": "dev@example.com",
       "GIT_COMMITTER_NAME": "Komorebi", "GIT_COMMITTER_EMAIL": "dev@example.com",
       "GIT_AUTHOR_DATE": "1798178400 +0900", "GIT_COMMITTER_DATE": "1798178400 +0900"}


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=ENV).stdout.strip()


with tempfile.TemporaryDirectory() as tmp:
    real, mine = Path(tmp) / "real", Path(tmp) / "mine"
    shutil.copytree(HERE.parent / "sample", real)
    shutil.copytree(HERE.parent / "sample", mine)
    git("init", "-q", "-b", "main", cwd=real)
    git("add", "-A", cwd=real)
    t1 = git("write-tree", cwd=real)
    c1 = git("commit-tree", t1, "-m", "最初のメニュー", cwd=real)
    minigit.init(mine)
    t2 = minigit.write_tree(mine, mine)
    c2 = minigit.commit(mine, t2, [], "最初のメニュー")
    minigit.update_ref(mine, "refs/heads/main", c2)
    print(f"tree   本物 {t1}\n       自作 {t2}  {'同じ' if t1 == t2 else '違う'}")
    print(f"commit 本物 {c1}\n       自作 {c2}  {'同じ' if c1 == c2 else '違う'}")
    r = subprocess.run(["git", "fsck", "--strict"], cwd=mine, capture_output=True, text=True)
    print("本物の git fsck（自作のリポジトリ）：", "問題なし" if r.returncode == 0 else r.stdout + r.stderr)
    print("本物の git log（自作のリポジトリ）：", git("log", "--format=%h %s", cwd=mine))
    print(git("cat-file", "-p", t2, cwd=mine))
