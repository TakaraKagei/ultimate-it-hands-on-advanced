"""ホストで動かす（git と作業フォルダの .venv）：自作の minigit と本物の git を比べ、山田さんのメモを確かめて git.json に書く。"""

import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANS = HERE.parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace/05-git/01-internals"
sys.path.insert(0, str(ANS))
import minigit as m  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "Komorebi", "GIT_AUTHOR_EMAIL": "dev@example.com",
       "GIT_COMMITTER_NAME": "Komorebi", "GIT_COMMITTER_EMAIL": "dev@example.com",
       "GIT_AUTHOR_DATE": "1798178400 +0900", "GIT_COMMITTER_DATE": "1798178400 +0900",
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def git(*args, cwd, env=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env or ENV)
    return r.stdout.strip() if r.returncode == 0 else "ERROR: " + r.stderr.strip()[:200]


res = {"git": git("--version", cwd=".")}
tmp = Path(tempfile.mkdtemp()).resolve()

# 1. 本物と同じ ID か
real, mine = tmp / "real", tmp / "mine"
shutil.copytree(WS / "sample", real)
shutil.copytree(WS / "sample", mine)
git("init", "-q", "-b", "main", cwd=real)
git("add", "-A", cwd=real)
t1 = git("write-tree", cwd=real)
c1 = git("commit-tree", t1, "-m", "最初のメニュー", cwd=real)
m.init(mine)
t2 = m.write_tree(mine, mine)
c2 = m.commit(mine, t2, [], "最初のメニュー")
m.update_ref(mine, "refs/heads/main", c2)
objs = list((mine / ".git/objects").rglob("*"))
res["match"] = {"tree_same": t1 == t2, "commit_same": c1 == c2, "tree": t2, "commit": c2,
                "fsck": git("fsck", "--strict", cwd=mine) or "OK", "log": git("log", "--format=%H %s", cwd=mine),
                "files": sum(1 for p in (WS / "sample").rglob("*") if p.is_file()),
                "objects": sum(1 for p in objs if p.is_file()),
                "blob_header": f"blob {len((WS / 'sample/menu.txt').read_bytes())}\\0"}

# 2. 同じツリーを2回コミット
a = m.commit(mine, t2, [], "同じ", when=(1798178400, "+0900"))
b = m.commit(mine, t2, [], "同じ", when=(1798178401, "+0900"))
c = m.commit(mine, t2, [], "同じ", when=(1798178400, "+0900"))
d = m.commit(mine, t2, [c2], "同じ", when=(1798178400, "+0900"))
res["same_tree"] = {"one_second_later_differs": a != b, "same_everything_same": a == c, "with_parent_differs": a != d}

# 3. SHA-256 のリポジトリ
s256 = tmp / "s256"
s256.mkdir()
git("init", "-q", "--object-format=sha256", cwd=s256)
shutil.copy(WS / "sample/menu.txt", s256 / "menu.txt")
h = git("hash-object", "menu.txt", cwd=s256)
res["sha256"] = {"git": h, "mine": m.object_id("blob", (WS / "sample/menu.txt").read_bytes(), "sha256"),
                 "len": len(h)}
res["sha256"]["same"] = res["sha256"]["git"] == res["sha256"]["mine"]

# 4. 毎日の CSV（山田さんの1）
dump = tmp / "dump"
dump.mkdir()
git("init", "-q", "-b", "main", cwd=dump)
rng = random.Random(0)
rows = [f"{i},M{rng.randint(1, 9999):04d},{rng.choice(['coffee', 'latte', 'cake'])},{rng.randint(1, 5)},2026-12-{1 + i % 25:02d}"
        for i in range(50000)]
sizes = []
for day in range(10):
    for _ in range(len(rows) // 100):                       # 1% の行を変える
        i = rng.randrange(len(rows))
        rows[i] = rows[i].rsplit(",", 2)[0] + f",{rng.randint(1, 5)},2026-12-{day + 1:02d}"
    (dump / "sales.csv").write_text("\n".join(rows) + "\n")
    sizes.append((dump / "sales.csv").stat().st_size)
    git("add", "sales.csv", cwd=dump)
    git("commit", "-q", "-m", f"day {day + 1}", cwd=dump)


def count(cwd):
    out = dict(line.split(": ") for line in git("count-objects", "-v", cwd=cwd).splitlines())
    return {"loose_kib": int(out["size"]), "pack_kib": int(out["size-pack"]), "count": int(out["count"])}


res["dump"] = {"csv_kib": round(sizes[-1] / 1024), "days": 10, "before_gc": count(dump)}
git("gc", "-q", cwd=dump)
res["dump"]["after_gc"] = count(dump)

# 5. ブランチを消したら（山田さんの3）。日付は今の時刻（reflog の期限は今からの日数で決まるので）
NOW = {k: v for k, v in ENV.items() if not k.endswith("_DATE")}
br = tmp / "branch"
br.mkdir()
git("init", "-q", "-b", "main", cwd=br, env=NOW)
(br / "a.txt").write_text("a\n")
git("add", "a.txt", cwd=br, env=NOW)
git("commit", "-q", "-m", "a", cwd=br, env=NOW)
git("checkout", "-q", "-b", "oops", cwd=br, env=NOW)
(br / "secret.txt").write_text("会員の電話番号（ダミー）\n")
git("add", "secret.txt", cwd=br, env=NOW)
git("commit", "-q", "-m", "oops", cwd=br, env=NOW)
oops = git("rev-parse", "HEAD", cwd=br, env=NOW)
git("checkout", "-q", "main", cwd=br, env=NOW)
git("branch", "-q", "-D", "oops", cwd=br, env=NOW)
res["branch_delete"] = {"after_delete": git("cat-file", "-t", oops, cwd=br, env=NOW),
                        "in_reflog": oops[:7] in git("reflog", "--format=%h", cwd=br, env=NOW)}
git("gc", "-q", "--prune=now", cwd=br, env=NOW)
res["branch_delete"]["after_gc_prune_now"] = git("cat-file", "-t", oops, cwd=br, env=NOW)
git("reflog", "expire", "--expire-unreachable=now", "--all", cwd=br, env=NOW)
git("gc", "-q", "--prune=now", cwd=br, env=NOW)
res["branch_delete"]["after_reflog_expire_and_gc"] = git("cat-file", "-t", oops, cwd=br, env=NOW)

# 6. 履歴を読む（H2）：本物の git と比べる
h2 = tmp / "hist"
h2.mkdir()
git("init", "-q", "-b", "main", cwd=h2)
env = dict(ENV)
for i, (branch, fname, text) in enumerate([("main", "menu.txt", "coffee\n"), ("main", "menu.txt", "coffee\nlatte\n"),
                                           ("feature", "cake.txt", "cake\n"), ("main", "menu.txt", "coffee\nlatte\ntea\n"),
                                           ("feature", "menu.txt", "coffee\nlatte\nmatcha\n")]):
    if i == 2:
        git("checkout", "-q", "-b", "feature", cwd=h2, env=env)
    if i == 3:
        git("checkout", "-q", "main", cwd=h2, env=env)
    if i == 4:
        git("checkout", "-q", "feature", cwd=h2, env=env)
    (h2 / fname).write_text(text)
    git("add", "-A", cwd=h2, env=env)
    env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{1798178400 + i * 60} +0900"
    git("commit", "-q", "-m", f"c{i}", cwd=h2, env=env)
mainc, featc = git("rev-parse", "main", cwd=h2), git("rev-parse", "feature", cwd=h2)
res["history"] = {
    "log_same": m.log(h2, featc) == git("log", "--first-parent", "--format=%H", "feature", cwd=h2).split(),
    "merge_base_same": m.merge_base(h2, mainc, featc) == [git("merge-base", "main", "feature", cwd=h2)],
    "diff_mine": m.diff_trees(h2, mainc, featc),
    "diff_git": [tuple(x.split("\t")) for x in git("diff", "--no-renames", "--name-status", "main", "feature", cwd=h2).splitlines()],
}
res["history"]["diff_same"] = [list(x) for x in res["history"]["diff_mine"]] == [list(x) for x in res["history"]["diff_git"]]

shutil.rmtree(tmp)
(HERE / "git.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
