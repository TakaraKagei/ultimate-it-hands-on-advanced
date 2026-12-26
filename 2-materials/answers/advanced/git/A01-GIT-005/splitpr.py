"""大きなプルリクエストを、順に積み重なる小さなプルリクエストに分ける（A01-GIT-005-H2 の模範解答）。"""

import os
import subprocess
import tempfile
from pathlib import PurePosixPath

ORDER = ["rename", "format", "generated", "docs"]


def git(repo, *args, env=None):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return r.stdout.strip()


def module_key(path):
    """コードとテストを同じ組にする名前：shop/points.py → points、tests/test_points.py → points。"""
    stem = PurePosixPath(path).stem
    return stem[5:] if stem.startswith("test_") else stem


def plan(changes):
    """[(組の名前, [パス])] を、適用する順に。

    1 rename：名前を変えた全部のファイル（中身は古いまま、場所だけ動かす）
    2 format・3 generated・4 docs：その種類のファイル
    5〜 code:<名前>：コードとテストを module_key ごとに（名前の順）
    中身の変わらない rename は 1 だけ、ほかの種類は自分の組に入る。空の組は作らない。
    """
    groups = [("rename", sorted(c.path for c in changes if c.status == "R"))]
    for kind in ORDER[1:]:
        groups.append((kind, sorted(c.path for c in changes if c.kind == kind)))
    code = {}
    for c in changes:
        if c.kind in ("code", "test"):
            code.setdefault(module_key(c.path), []).append(c.path)
    groups += [(f"code:{k}", sorted(v)) for k, v in sorted(code.items())]
    return [(name, paths) for name, paths in groups if paths]


def _tree_entry(repo, rev, path):
    """(mode, blob) か、なければ None。"""
    out = git(repo, "ls-tree", rev, "--", path)
    if not out:
        return None
    meta = out.split("\t")[0].split()
    return meta[0], meta[2]


def build(repo, base, head, changes, groups, prefix="split/"):
    """base から、groups の順に1つずつコミットを積み、それぞれにブランチを作る。

    [(ブランチの名前, コミット, ツリー, ファイルの数)] を返す。最後のツリーは head と同じになる。
    """
    by_path = {c.path: c for c in changes}
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        git(repo, "read-tree", base, env=env)
        parent, out = git(repo, "rev-parse", f"{base}^{{commit}}"), []
        for n, (name, paths) in enumerate(groups, 1):
            for path in paths:
                c = by_path[path]
                if name == "rename":
                    mode, blob = _tree_entry(repo, base, c.old_path)
                    git(repo, "update-index", "--force-remove", c.old_path, env=env)
                    git(repo, "update-index", "--add", "--cacheinfo", f"{mode},{blob},{path}", env=env)
                elif c.status == "D":
                    git(repo, "update-index", "--force-remove", path, env=env)
                else:
                    mode, blob = _tree_entry(repo, head, path)
                    git(repo, "update-index", "--add", "--cacheinfo", f"{mode},{blob},{path}", env=env)
            tree = git(repo, "write-tree", env=env)
            commit = git(repo, "commit-tree", tree, "-p", parent, "-m", f"{n}/{len(groups)} {name}（{len(paths)}ファイル）")
            branch = f"{prefix}{n}-{name.replace(':', '-')}"
            git(repo, "update-ref", f"refs/heads/{branch}", commit)
            out.append((branch, commit, tree, len(paths)))
            parent = commit
    return out
