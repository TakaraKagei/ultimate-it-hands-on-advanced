"""ホストで動かす（git と作業フォルダの .venv）：bisect の回数・邪魔が入ったときの正しさ・squash した履歴を測って bisect.json に書く。"""

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace/05-git/03-bisect"
tmp = Path(tempfile.mkdtemp()).resolve()
ws = tmp / "ws"                                   # 作業フォルダと同じ形に写す（speedcheck は tools/bench.py を読む）
shutil.copytree(WS / "tools", ws / "tools")
shutil.copy(HERE.parent / "speedcheck.py", ws / "speedcheck.py")
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ws / "tools"))
sys.path.insert(0, str(ws))
import bench  # noqa: E402
import make_history  # noqa: E402
import mybisect  # noqa: E402
import speedcheck  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout.strip()


res = {}
H = make_history.make(tmp / "h")
Q = make_history.make(tmp / "q", squash=True)
slow = git(H, "log", "--format=%H", "--grep=重なりの確かめ方")
n = int(git(H, "rev-list", "--count", "v1.0..v2.0"))
res["history"] = {"commits": int(git(H, "rev-list", "--count", "HEAD")), "between": n,
                  "first_parent_between": int(git(H, "rev-list", "--count", "--first-parent", "v1.0..v2.0")),
                  "log2": round(math.log2(n), 1), "slow": slow[:7]}
git(H, "checkout", "-q", "v1.0")
fast_t = sorted(bench.once(bench.load_search(H)) for _ in range(7))
git(H, "checkout", "-q", "v2.0")
slow_t = sorted(bench.once(bench.load_search(H)) for _ in range(7))
git(H, "checkout", "-q", "main")
res["speed_ms"] = {"v1.0_min": round(fast_t[0] * 1000, 2), "v2.0_min": round(slow_t[0] * 1000, 2)}
broken = 0
for c in git(H, "rev-list", "v2.0").split():
    if "def unfinished(:" in git(H, "show", f"{c}:menu_search.py"):
        broken += 1
res["history"]["broken_commits"] = broken

t = time.perf_counter()
first, steps, skips = speedcheck.run_bisect(H, "v1.0", "v2.0")
res["git_bisect_run"] = {"found": first == slow, "steps": steps, "skips": skips, "sec": round(time.perf_counter() - t, 2)}


def tester(repo):
    def test(c):
        git(repo, "checkout", "-q", c)
        return {0: "good", 1: "bad", 125: "skip"}[speedcheck.main([], folder=repo)]
    return test


P = mybisect.load_parents(H)
v1, v2 = git(H, "rev-parse", "v1.0"), git(H, "rev-parse", "v2.0")
f1, t1 = mybisect.bisect_dag(P, v1, v2, tester(H))
f2, t2 = mybisect.bisect_dag(P, v1, v2, tester(H), first_parent=True)
inner_first, inner_t = mybisect.bisect_dag(P, git(H, "rev-parse", f2 + "^1"), f2, tester(H))
git(H, "checkout", "-q", "main")
res["mybisect"] = {"found": f1 == slow, "tests": len(t1),
                   "first_parent": {"merge": git(H, "log", "-1", "--format=%s", f2), "tests": len(t2),
                                    "then_inside": {"found": inner_first == slow, "tests": len(inner_t)}}}

# 邪魔が入るとき：1回だけ・5回の中央値・5回の最小値
env = {**os.environ, "UITHO_NOISE": "0.3"}
trials = 20
res["noise"] = {"p": 0.3, "trials": trials}
for name, args in [("once", ["--repeat", "1"]), ("median5", ["--repeat", "5", "--stat", "median"]), ("min5", ["--repeat", "5", "--stat", "min"])]:
    t = time.perf_counter()
    hits = sum(speedcheck.run_bisect(H, "v1.0", "v2.0", args, env=env)[0] == slow for _ in range(trials))
    res["noise"][name] = {"correct": hits, "sec_per_run": round((time.perf_counter() - t) / trials, 2)}

# squash した履歴
qfirst, qsteps, qskips = speedcheck.run_bisect(Q, "v1.0", "v2.0")
stat = git(Q, "show", "--shortstat", "--format=%s", qfirst).splitlines()
nstat = git(H, "show", "--shortstat", "--format=%s", slow).splitlines()
res["squash"] = {"commits": int(git(Q, "rev-list", "--count", "HEAD")), "steps": qsteps, "skips": qskips,
                 "found_subject": stat[0], "found_stat": stat[-1].strip(),
                 "normal_subject": nstat[0], "normal_stat": nstat[-1].strip(),
                 "same_final_tree": git(Q, "rev-parse", "v2.0^{tree}") == git(H, "rev-parse", "v2.0^{tree}")}

shutil.rmtree(tmp)
(HERE / "bisect.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
