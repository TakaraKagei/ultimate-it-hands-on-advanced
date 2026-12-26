"""ホストで動かす（git と作業フォルダの .venv）：秘密を push した場面で、山田さんの対応と正しい対応を比べて leak.json に書く。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "1-workspace/05-git/02-leak/tools"))
import leakscan  # noqa: E402
import make_incident  # noqa: E402
import rewrite  # noqa: E402

ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "FILTER_BRANCH_SQUELCH_WARNING": "1",
       "GIT_AUTHOR_NAME": "Bob", "GIT_AUTHOR_EMAIL": "bob@example.com", "GIT_COMMITTER_NAME": "Bob",
       "GIT_COMMITTER_EMAIL": "bob@example.com"}


def git(repo, *args, ok=False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=ENV)
    if r.returncode and not ok:
        raise RuntimeError(f"git {args}: {r.stderr}")
    return r.stdout.strip() if not r.returncode else "ERROR: " + r.stderr.strip().splitlines()[-1]


def summary(repo):
    """見つけた秘密：{種類: [届く場所]}。"""
    out = {}
    for f in leakscan.scan_repo(repo):
        out.setdefault(f.kind, sorted({p[0] for p in f.places}) or ["（どこからも届かないが、まだある）"])
    return out


def copy_incident(dst):
    """場面を写し、クローンの origin を写した先の origin.git に向け直す。"""
    shutil.copytree(base, dst)
    for who in ("yamada", "bob"):
        git(dst / who, "remote", "set-url", "origin", str(dst / "origin.git"))
    return dst / "yamada", dst / "origin.git", dst / "bob"


def has_env(repo, ref):
    return ".env" in git(repo, "ls-tree", "-r", "--name-only", ref).split()


tmp = Path(tempfile.mkdtemp()).resolve()
res = {}
base = tmp / "base"
p = make_incident.make(base)
old_main = git(p["yamada"], "rev-parse", "main")
t = time.perf_counter()
res["before"] = {"yamada": summary(p["yamada"]), "objects": len(leakscan.objects(p["yamada"]))}
res["scan_sec"] = round(time.perf_counter() - t, 3)
keys = json.loads(p["keys"].read_text())
pushed = make_incident.T0 + 61 * 60
res["timeline_min"] = {"push_to_unknown_use": (keys["usage"][2]["at"] - pushed) // 60, "noticed_after": 6 * 60 + 9}

# 1. 山田さんの対応：main だけ filter-branch → force push
y1 = tmp / "y1"
Y, O, B = copy_incident(y1)
git(Y, "filter-branch", "--index-filter", "git rm -q --cached --ignore-unmatch .env", "main")
git(Y, "push", "-q", "--force", "origin", "main")
res["yamada_way"] = {
    "yamada_left": summary(Y),
    "origin_left": summary(O),
    "origin_old_commit": git(O, "cat-file", "-t", old_main, ok=True),
    "log_p_shows_env_on_main": has_env(Y, "main"),
    "bare_has_reflog": (O / "logs").exists(),
}
b_merge = y1 / "bob_merge"
shutil.copytree(B, b_merge)
git(b_merge, "pull", "-q", "--no-rebase")
res["yamada_way"]["bob_merge_main_has_env"] = has_env(b_merge, "main")
git(b_merge, "push", "-q", "origin", "main")
res["yamada_way"]["origin_main_has_env_after_bob_push"] = has_env(O, "main")
y2 = tmp / "y2"                                   # 同じ山田さんの対応のあと、ボブさんが rebase で取りこむ場合
Y2, O2, B2 = copy_incident(y2)
git(Y2, "filter-branch", "--index-filter", "git rm -q --cached --ignore-unmatch .env", "main")
git(Y2, "push", "-q", "--force", "origin", "main")
b_rebase = B2
git(b_rebase, "pull", "-q", "--rebase")
res["yamada_way"]["bob_rebase_main_has_env"] = has_env(b_rebase, "main")
res["yamada_way"]["bob_rebase_kept_own_commit"] = git(b_rebase, "log", "-1", "--format=%s")

# 2. 自作の rewrite と filter-branch は同じ ID になるか（消すだけ）
fb, mine = tmp / "fb", tmp / "mine"
shutil.copytree(base / "yamada", fb)
shutil.copytree(base / "yamada", mine)
git(fb, "filter-branch", "--index-filter", "git rm -q --cached --ignore-unmatch .env deploy/id_deploy",
    "--tag-name-filter", "cat", "--", "--branches", "--tags")
rewrite.rewrite(mine, drop_paths=[".env", "deploy/id_deploy"])
res["same_as_filter_branch"] = {r: git(fb, "rev-parse", r) == git(mine, "rev-parse", r) for r in ("main", "feature/menu", "v1.0")}
res["unchanged_commits_keep_id"] = git(mine, "rev-parse", "v1.0") == git(base / "yamada", "rev-parse", "v1.0")
res["filter_branch_backup_refs"] = git(fb, "for-each-ref", "--format=%(refname)", "refs/original").split()

# 3. 正しい対応：鍵を無効に → すべての参照を書きかえ → 手元を消す → 共有の場所へ → 共有の場所の gc → みんな取り直す
ok = tmp / "ok"
Y, O, _ = copy_incident(ok)
t = time.perf_counter()
cm = rewrite.rewrite(Y, drop_paths=[".env", "deploy/id_deploy"],
                     replace={make_incident.DB_PASSWORD.encode(): b"***REMOVED***"})
res["right_way"] = {"rewrite_sec": round(time.perf_counter() - t, 3),
                    "commits_changed": sum(1 for a, b in cm.items() if a != b), "commits": len(cm),
                    "yamada_before_forget": summary(Y)}
rewrite.forget(Y)
res["right_way"]["yamada_after_forget"] = summary(Y)
git(Y, "push", "-q", "--force-with-lease", "origin", "main", "feature/menu")
git(Y, "push", "-q", "--force", "origin", "--tags")
rewrite.forget(Y)
res["right_way"]["yamada_after_push_and_forget"] = summary(Y)
res["right_way"]["origin_old_commit_after_push"] = git(O, "cat-file", "-t", old_main, ok=True)
res["right_way"]["origin_after_push"] = summary(O)
early = ok / "clone_before_gc"
git(ok, "clone", "-q", str(O), str(early))
res["right_way"]["clone_before_gc"] = summary(early)                # パスで指定：objects を写す（ハードリンク）
early2 = ok / "clone_before_gc_url"
git(ok, "clone", "-q", "file://" + str(O), str(early2))
res["right_way"]["clone_before_gc_file_url"] = summary(early2)    # file://：ふつうの転送で、届くものだけ
git(O, "gc", "-q", "--prune=now")
res["right_way"]["origin_old_commit_after_gc"] = git(O, "cat-file", "-t", old_main, ok=True)
res["right_way"]["origin_after_gc"] = summary(O)
fresh = ok / "bob2"
git(ok, "clone", "-q", str(O), str(fresh))
res["right_way"]["fresh_clone"] = summary(fresh)
res["right_way"]["old_bob_clone_still"] = summary(ok / "bob")

shutil.rmtree(tmp)
(HERE / "leak.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
