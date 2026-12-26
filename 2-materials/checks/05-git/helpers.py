"""05章の動作確認で使う共通部品。"""

import importlib
import os
import subprocess
import sys
from pathlib import Path

TARGET = Path(os.environ.get("UITHO_TARGET", "."))

GIT_ENV = {**os.environ, "GIT_AUTHOR_NAME": "Komorebi", "GIT_AUTHOR_EMAIL": "dev@example.com",
           "GIT_COMMITTER_NAME": "Komorebi", "GIT_COMMITTER_EMAIL": "dev@example.com",
           "GIT_AUTHOR_DATE": "1798178400 +0900", "GIT_COMMITTER_DATE": "1798178400 +0900",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def load(name: str, folder: Path | None = None):
    """学習者のフォルダから、モジュール name を新しく読み込む。"""
    folder = folder or TARGET
    for key in [k for k in sys.modules if k == name.split(".")[0] or k.startswith(name.split(".")[0] + ".")]:
        del sys.modules[key]
    sys.path.insert(0, str(folder))
    try:
        return importlib.import_module(name)
    except SyntaxError as e:
        raise AssertionError(f"{e.filename} の {e.lineno}行目に、書き方の誤りがあります") from None
    finally:
        sys.path.remove(str(folder))


def git(*args, cwd, env=None, check=True):
    """本物の git を動かして、標準出力を返す。"""
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env or GIT_ENV)
    if check and r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} が失敗：{r.stderr.strip()}")
    return r.stdout.strip()


def small_repo(tmp, base_files, head_files, renames=()):
    """base と head の2つのコミットを持つ小さなリポジトリ。(repo, "main", "feature")。

    ブランチの名前を "head" にしないこと（大文字と小文字を区別しないファイルシステムでは HEAD と重なる）。
    """
    from pathlib import Path
    repo = Path(tmp) / "r"
    repo.mkdir()
    git("init", "-q", "-b", "main", cwd=repo)
    for name, text in base_files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    git("add", "-A", cwd=repo)
    git("commit", "-qm", "base", cwd=repo)
    git("switch", "-q", "-c", "feature", cwd=repo)
    for old, new in renames:
        (repo / new).parent.mkdir(parents=True, exist_ok=True)
        git("mv", old, new, cwd=repo)
    for name, text in head_files.items():
        p = repo / name
        if text is None:
            git("rm", "-q", name, cwd=repo)
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git("add", "-A", cwd=repo)
    git("commit", "-qm", "head", cwd=repo)
    git("switch", "-q", "main", cwd=repo)
    return repo, "main", "feature"
