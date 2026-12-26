"""ホストで動かす（git・ssh-keygen と作業フォルダの .venv）：push の決まり・署名の確かめにかかる時間・リリースノート・タグを動かしたときを測って release.json に書く。"""

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "1-workspace/05-git/04-release/tools"))
import release  # noqa: E402
import setup  # noqa: E402
import try_pushes  # noqa: E402

RULES = HERE.parent / "rules.py"
tmp = Path(tempfile.mkdtemp()).resolve()
res = {"git": setup.run(tmp, "git", "--version").stdout.strip()}

# 1. いろいろな push
res["pushes"] = [{"name": n, "expected": e, "accepted": a, "message": m} for n, e, a, m in try_pushes.run_all(tmp / "try", RULES)]

# 2. 署名つきコミット50個の push：決まりあり・なし
times = {}
for label, hook in [("with_rules", True), ("no_hook", False)]:
    p = setup.make(tmp / label, RULES)
    if not hook:
        (p["server"] / "hooks" / "pre-receive").unlink()
    for i in range(50):
        try_pushes.commit(p["alice"], f"f{i}.py", f"feat: 機能 {i}", 100 + i)
    t = time.perf_counter()
    setup.run(p["alice"], "git", "push", "-q", "origin", "main")
    times[label] = round(time.perf_counter() - t, 2)
res["push_50_signed_sec"] = times

# 3. リリースノート
p = setup.make(tmp / "rel", RULES)
msgs = ["feat(menu): 並べ替えを足す", "fix: 全角の空白で検索できない", "docs: 使い方を書く", "検索を少し速くした",
        "feat(points)!: ポイントの計算を税こみの金額にする", "chore: 道具の版を上げる",
        "fix(menu): 並べ替えで同じ名前が消える\n\nくわしい説明。", "refactor: 名前を整える\n\nBREAKING CHANGE: search の引数の順番が変わる"]
for i, m in enumerate(msgs):
    (p["alice"] / f"r{i}.txt").write_text(m)
    setup.run(p["alice"], "git", "add", "-A")
    setup.run(p["alice"], "git", "commit", "-qm", m, env=setup.base_env(200 + i))
tag = release.latest_tag(p["alice"])
commits = release.collect(p["alice"], tag)
res["release"] = {"latest_tag": tag, "commits": len(commits),
                  "next_all": release.next_version(tag, [m for _, m in commits]),
                  "next_fix_only": release.next_version(tag, ["fix: a", "docs: b"]),
                  "next_feat": release.next_version(tag, ["fix: a", "feat: b"]),
                  "next_docs_only": release.next_version(tag, ["docs: b", "chore: c"]),
                  "notes": release.release_notes(release.next_version(tag, [m for _, m in commits]), commits)}

# 4. 山田さんのやり方：タグを動かす（決まりのない共有のリポジトリ）
p = setup.make(tmp / "yamada", RULES)
(p["server"] / "hooks" / "pre-receive").unlink()
user = tmp / "yamada" / "customer"
setup.run(tmp, "git", "clone", "-q", str(p["server"]), str(user))
old = setup.run(user, "git", "rev-parse", "v1.0.0").stdout.strip()
try_pushes.commit(p["alice"], "hotfix.py", "fix: 急ぎの修正", 300)
setup.run(p["alice"], "git", "tag", "-f", "v1.0.0")
setup.run(p["alice"], "git", "push", "-q", "-f", "origin", "main", "v1.0.0")
r = setup.run(user, "git", "fetch", "--tags", check=False)
res["moved_tag"] = {"server_v1.0.0_changed": setup.run(p["server"], "git", "rev-parse", "v1.0.0").stdout.strip() != old,
                    "customer_fetch_rc": r.returncode,
                    "customer_message": [x.strip() for x in r.stderr.splitlines() if "v1.0.0" in x][:2],
                    "customer_still_old": setup.run(user, "git", "rev-parse", "v1.0.0").stdout.strip() == old}
fresh = tmp / "yamada" / "new_customer"
setup.run(tmp, "git", "clone", "-q", str(p["server"]), str(fresh))
res["moved_tag"]["new_customer_gets_new"] = setup.run(fresh, "git", "rev-parse", "v1.0.0").stdout.strip() != old

shutil.rmtree(tmp)
(HERE / "release.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
