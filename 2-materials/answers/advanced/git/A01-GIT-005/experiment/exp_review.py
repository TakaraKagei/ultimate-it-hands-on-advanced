"""ホストで動かす（git と作業フォルダの .venv）：大きなプルリクエストを分類・分割し、隠れた変化（性能・安全・権限）を測って review.json に書く。"""

import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(ROOT / "1-workspace/05-git/05-review/tools"))
import make_pr  # noqa: E402
import prstats  # noqa: E402
import splitpr  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout


def export(repo, rev, dest):
    data = subprocess.run(["git", "-C", str(repo), "archive", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(dest, filter="data")


def unit(folder):
    r = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=folder, capture_output=True, text=True)
    return {"ok": r.returncode == 0, "last": r.stderr.strip().splitlines()[-1]}


def load_orders(folder):
    spec = importlib.util.spec_from_file_location(f"orders_{folder.name}", folder / "shop" / "orders.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


tmp = Path(tempfile.mkdtemp()).resolve()
repo = make_pr.make(tmp / "shop")
B, H = "main", "yamada/refactor"
res = {}
t = time.perf_counter()
ch = prstats.analyze(repo, B, H)
res["analyze_sec"] = round(time.perf_counter() - t, 2)
res["summary"] = prstats.summary(ch)
res["api_changes"] = prstats.api_changes(repo, B, H, ch)
res["shortstat"] = git(repo, "diff", "--shortstat", B, H).strip()

groups = splitpr.plan(ch)
stack = splitpr.build(repo, B, H, ch, groups)
res["split"] = []
for (name, paths), (branch, commit, tree, n) in zip(groups, stack):
    d = tmp / "x" / branch.replace("/", "_")
    export(repo, commit, d)
    lines = sum(c.added + c.deleted for c in ch if c.path in paths)
    res["split"].append({"branch": branch, "files": n, "lines": lines, "tests": unit(d)})
res["split_final_same_tree"] = stack[-1][2] == git(repo, "rev-parse", f"{H}^{{tree}}").strip()

# 隠れた変化を、もとの版と山田さんの版で比べる
vb, vh = tmp / "vb", tmp / "vh"
export(repo, B, vb)
export(repo, H, vh)
ob, oh = load_orders(vb), load_orders(vh)


def big(m, n):
    db = m.connect()
    db.executemany("insert into members(id, name) values (?, ?)", [(i, f"会員{i}") for i in range(1, 51)])
    db.executemany("insert into orders(member_id, item, total) values (?, ?, ?)",
                   [(1 if i % 2 else 2 + i % 49, f"item{i}", 400) for i in range(n)])
    return db


perf = {}
for n in (1000, 10000):
    row = {}
    for label, m in (("main", ob), ("yamada", oh)):
        db = big(m, n)
        t = time.perf_counter()
        for _ in range(5):
            rows = m.list_orders(db, 1)
        row[label] = {"ms": round((time.perf_counter() - t) / 5 * 1000, 2), "rows": len(rows)}
    perf[str(n)] = row
res["list_orders"] = perf
res["list_orders"]["queries_yamada_per_call"] = 1 + perf["10000"]["yamada"]["rows"]

attack = "' OR '1'='1"
sec = {}
for label, m in (("main", ob), ("yamada", oh)):
    db = big(m, 30)
    try:
        sec[label] = {"rows": len(m.find_by_item(db, attack))}
    except Exception as e:
        sec[label] = {"error": type(e).__name__}
    try:
        m.find_by_item(db, "it's")
        sec[label]["apostrophe"] = "ok"
    except Exception as e:
        sec[label]["apostrophe"] = f"{type(e).__name__}: {e}"
res["find_by_item"] = {"input": attack, "orders_in_db": 30, **sec}

db = big(oh, 10)
other = db.execute("select id from orders where member_id != 1 limit 1").fetchone()[0]
oh.cancel(db, other)
res["cancel_other_member_yamada"] = db.execute("select status from orders where id = ?", (other,)).fetchone()[0]
pts = {}
for label, folder in (("main", vb), ("yamada", vh)):
    spec = importlib.util.spec_from_file_location(f"points_{label}", folder / "shop" / "points.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    pts[label] = {str(x): m.earn(x) for x in (150, 250, 350, 1050, 1150)}
res["earn"] = pts
cnt = {"changed_of_5000": 0}
spec_b = importlib.util.spec_from_file_location("pb", vb / "shop" / "points.py")
mb = importlib.util.module_from_spec(spec_b)
spec_b.loader.exec_module(mb)
spec_h = importlib.util.spec_from_file_location("ph", vh / "shop" / "points.py")
mh = importlib.util.module_from_spec(spec_h)
spec_h.loader.exec_module(mh)
cnt["changed_of_5000"] = sum(1 for x in range(1, 5001) if mb.earn(x) != mh.earn(x))
res["earn"]["totals_1_to_5000_changed"] = cnt["changed_of_5000"]

# 落とし穴：Python では字下げが意味を持つ。-w は字下げの変化も無視する
trap = small = tmp / "trap"
small.mkdir()
git(small, "init", "-q", "-b", "main")
(small / "pay.py").write_text("def pay(total, member):\n    if member:\n        total = total - 50\n        log(total)\n    return total\n")
subprocess.run(["git", "-C", str(small), "add", "-A"], check=True)
subprocess.run(["git", "-C", str(small), "-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-qm", "a"], check=True)
(small / "pay.py").write_text("def pay(total, member):\n    if member:\n        total = total - 50\n    log(total)\n    return total\n")
res["indent_trap"] = {"diff_lines": git(small, "diff", "--numstat").split()[:2],
                      "diff_w_lines": git(small, "diff", "-w", "--ignore-blank-lines", "--numstat").split()[:2]}

shutil.rmtree(tmp)
(HERE / "review.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
