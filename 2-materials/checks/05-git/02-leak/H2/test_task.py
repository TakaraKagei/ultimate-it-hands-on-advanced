"""A01-GIT-002-H2 のチェック内容。"""

import os
import shutil
import tempfile
from pathlib import Path

from helpers import GIT_ENV, TARGET, git, load

FB_ENV = {**GIT_ENV, "FILTER_BRANCH_SQUELCH_WARNING": "1"}


def scenario(tmp):
    mk = load("make_incident", TARGET / "tools")
    return mk, mk.make(Path(tmp) / "incident")


def test_1_ファイルを消すとfilter_branchと同じ():
    rw = load("rewrite")
    with tempfile.TemporaryDirectory() as tmp:
        mk, p = scenario(tmp)
        fb, mine = Path(tmp) / "fb", Path(tmp) / "mine"
        shutil.copytree(p["yamada"], fb)
        shutil.copytree(p["yamada"], mine)
        git("filter-branch", "--index-filter", "git rm -q --cached --ignore-unmatch .env deploy/id_deploy",
            "--tag-name-filter", "cat", "--", "--branches", "--tags", cwd=fb, env=FB_ENV)
        old = {r: git("rev-parse", r, cwd=mine) for r in ("main", "feature/menu", "v1.0")}
        cm = rw.rewrite(mine, drop_paths=[".env", "deploy/id_deploy"])
        for r in old:
            assert git("rev-parse", r, cwd=mine) == git("rev-parse", r, cwd=fb), f"{r} の ID が filter-branch と違う"
        assert cm[old["main"]] == git("rev-parse", "main", cwd=mine)
        assert cm[old["v1.0"]] == old["v1.0"], "変わらないコミットは同じ ID"
        assert "deploy" not in git("ls-tree", "--name-only", "main", cwd=mine).split(), "空になったフォルダは消える"
        assert git("log", "--format=%an %ad %s", "main", cwd=mine) == git("log", "--format=%an %ad %s", old["main"], cwd=mine)
        assert git("for-each-ref", "refs/original", cwd=mine) == "", "rewrite は refs/original を作らない"


def test_2_文字列を置きかえる_注釈付きタグ():
    rw = load("rewrite")
    with tempfile.TemporaryDirectory() as tmp:
        mk, p = scenario(tmp)
        repo = p["yamada"]
        git("tag", "-a", "v1.1", "-m", "メニューの版", "feature/menu", cwd=repo)
        first = git("rev-list", "--max-parents=0", "main", cwd=repo)
        rw.rewrite(repo, replace={mk.DB_PASSWORD.encode(): b"***REMOVED***"})
        assert git("rev-list", "--max-parents=0", "main", cwd=repo) == first
        assert git("show", "v1.0~1:config.py", cwd=repo).endswith('DB_PASSWORD = "***REMOVED***"')
        assert mk.DB_PASSWORD not in git("log", "-p", "--branches", "--tags", "--not", "--remotes", "--", "config.py", cwd=repo)
        assert git("cat-file", "-t", "v1.1", cwd=repo) == "tag"
        assert git("rev-parse", "v1.1^{commit}", cwd=repo) == git("rev-parse", "feature/menu", cwd=repo)
        assert "メニューの版" in git("cat-file", "-p", "v1.1", cwd=repo)
        assert git("rev-parse", "origin/main", cwd=repo) != git("rev-parse", "main", cwd=repo), "リモートの追跡ブランチは書きかえない"


def test_3_手元から消す():
    rw = load("rewrite")
    with tempfile.TemporaryDirectory() as tmp:
        mk, p = scenario(tmp)
        repo = p["yamada"]
        blob = git("rev-parse", "main:.env", cwd=repo)
        git("remote", "remove", "origin", cwd=repo)
        rw.rewrite(repo, drop_paths=[".env", "deploy/id_deploy"])
        assert git("cat-file", "-t", blob, cwd=repo) == "blob", "書きかえただけでは、まだある"
        rw.forget(repo)
        r = git("cat-file", "-t", blob, cwd=repo, check=False)
        assert r == "", "forget のあとは、古いブロブが消えている（reflog・索引・refs/original を確かめる）"
        assert (repo / ".env").exists(), "作業フォルダのファイルは消さない"
        assert ".env" not in git("ls-files", cwd=repo).split(), "索引からは外れている"
