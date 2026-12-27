"""1 人で全部読む場合と、Subagent に分ける場合を比べる。

    python 15-aidev/05-subagent/tools/run_compare.py
"""

import json
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import orchestrate  # noqa: E402
from mock_worker import Worker  # noqa: E402

ROOT = L / "fixtures" / "logs"
SINCE = "2026-12-26T13:50:00"   # 「14 時ごろから決済が通らない」と言われた。その少し前から見る
files = sorted(p.name for p in ROOT.glob("*.log"))
sizes = {f: (ROOT / f).stat().st_size for f in files}
out = {}

# 1. 1 人で全部読む：読んだものが、そのまま自分の会話に積もる
t0 = time.perf_counter()
solo = Worker(ROOT, "main").run({"id": "all", "files": files})
out["solo"] = {"seconds": round(time.perf_counter() - t0, 2), "main_chars": solo["read_chars"], "worker_chars": 0}
print(f"1 人で読む      ：{out['solo']['seconds']:5.2f} 秒  会話に積もる {solo['read_chars']:>9,} 文字")

# 2. 4 つの Subagent に分ける：会話には短い報告だけが戻る
for crosscheck in (False, True):
    tasks = orchestrate.plan(files, sizes, 4)

    def factory(i):  # payments のログを受け持った係が、作り話をする
        return Worker(ROOT, f"sub{i + 1}", sloppy=any("payments" in f for f in tasks[i]["files"]))
    t0 = time.perf_counter()
    results = orchestrate.run_all(tasks, factory, max_workers=4, timeout=30)
    briefs = [orchestrate.brief(r, 600) for r in results]
    acc = orchestrate.accounting(results, briefs)
    row = {"seconds": round(time.perf_counter() - t0, 2), **acc, "tasks": [t["files"] for t in tasks]}
    if crosscheck:
        import crosscheck as cc
        claims = [c for r in results if "claims" in r for c in r["claims"]]
        ok, bad = cc.crosscheck(claims, ROOT)
        redo = cc.redo_ids(tasks, bad)
        again = [t for t in tasks if t["id"] in redo]
        fresh = orchestrate.run_all(again, lambda i: Worker(ROOT, f"check{i + 1}"), max_workers=4, timeout=30)
        ok2, bad2 = cc.crosscheck([c for r in fresh if "claims" in r for c in r["claims"]], ROOT)
        ok = [c for c in ok if not ({c["file"]} & {f for t in again for f in t["files"]})] + ok2
        row["seconds_with_redo"] = round(time.perf_counter() - t0, 2)
        row["redo"] = redo
        first = cc.timeline(ok, SINCE)[0]
        row.update({"accepted": len(ok), "rejected": bad, "first_error": first})
        row["changes"] = sorted((c for c in ok if "deploy" in c["text"]), key=lambda c: c["time"])
        out["delegated_checked"] = row
        print(f"確かめつき      ：{row['seconds_with_redo']:5.2f} 秒  却下 {len(bad)}・やり直し {redo}・採用 {len(ok)}")
        for b in bad:
            print(f"  却下：{b['file']}:{b['line']} {b['reason']}「{b['text'][:40]}」")
        print(f"  最初の ERROR：{first['time']} {first['file']}:{first['line']} {first['text']}")
        for c in row["changes"]:
            print(f"  その前の変更：{c['time']} {c['file']}:{c['line']} {c['text']}")
    else:
        out["delegated"] = row
        print(f"4 つに分ける    ：{row['seconds']:5.2f} 秒  会話に積もる {acc['main_chars']:>9,} 文字"
              f"（係が読んだ合計 {acc['worker_chars']:,} 文字）")
        claims = [c for r in results if "claims" in r for c in r["claims"]]
        first = min((c for c in claims if c["level"] == "ERROR" and c["time"] >= SINCE), key=lambda c: c["time"])
        print(f"  確かめないと、13:50 からの最初の ERROR は：{first['time']} {first['file']}:{first['line']} {first['text']}")
        row["first_error_unchecked"] = first

# 3. 係の数を変える
out["by_n"] = []
for n in (1, 2, 4, 6, 12):
    tasks = orchestrate.plan(files, sizes, n)
    t0 = time.perf_counter()
    results = orchestrate.run_all(tasks, lambda i: Worker(ROOT, f"sub{i + 1}"), max_workers=n, timeout=60)
    sec = round(time.perf_counter() - t0, 2)
    turns = sum(r["turns"] for r in results)
    out["by_n"].append({"n": n, "seconds": sec, "turns": turns})
    print(f"係 {n:>2} 人：{sec:5.2f} 秒・頼みの回数の合計 {turns}")

(L / "out").mkdir(exist_ok=True)
(L / "out" / "compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
