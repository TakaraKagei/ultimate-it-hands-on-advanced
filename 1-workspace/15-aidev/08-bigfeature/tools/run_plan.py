"""AI の計画と、直した計画を確かめ、人数ごとの日数を見積もり、公開のしかたを比べる。

    python 15-aidev/08-bigfeature/tools/run_plan.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import flags  # noqa: E402
import plan  # noqa: E402
import population  # noqa: E402

out = {}
ai = plan.load(L / "fixtures" / "ai_plan.json")
issues = plan.validate(ai)
print("== AI の計画")
for code, tid, msg in issues:
    print(f"  {code:<12} {msg}")
out["ai_issues"] = issues

v2 = plan.load(L / "fixtures" / "plan_v2.json")
print("\n== 直した計画：問題", plan.validate(v2))
days, path = plan.critical_path(v2)
print(f"  いちばん長い鎖：{days} 日  {' → '.join(path)}")
out["critical"] = {"days": days, "path": path, "total_days": sum(t["days"] for t in v2)}
out["by_workers"] = []
for w in (1, 2, 3, 4, 6):
    d, sched = plan.schedule(v2, w)
    out["by_workers"].append({"workers": w, "days": d, "plan": sched})
    print(f"  {w} 人：{d} 日")

users = population.users()
print("\n== 公開のしかた（古いアプリだけで落ちる不具合がある）")
plans = {"一度に全員": [{"percent": 100}],
         "段階的に": [{"staff": True, "percent": 0}, {"percent": 1}, {"percent": 5}, {"percent": 25}, {"percent": 100}]}
out["rollout"] = {}
for name, stages in plans.items():
    r = flags.rollout(users, "pickup-time", stages, population.bug_old_app, threshold=0.02, min_users=50)
    out["rollout"][name] = r
    st = r["stopped_at"]
    print(f"  {name}：止まった段階 {st}（{'' if st is None else r['stages'][st]}）・不具合に当たった人 {r['affected']}")
    for s in r["stages"]:
        print(f"     {'社員' if s['staff'] else str(s['percent']) + '%':<6} 有効 {s['enabled']:>6} 人  エラー {s['errors']:>5}（{s['rate']:.1%}）")
print("\n5% → 25% で、5% の人は全員そのまま：", flags.monotonic(users, "pickup-time", 5, 25))
c = [round(sum(flags.enabled({"name": "pickup-time", "percent": p}, u) for u in users) / len(users) * 100, 2) for p in (1, 5, 25, 50)]
print("割合 1・5・25・50% で、実際に有効になった人の割合：", c)
out["actual_percent"] = c
(L / "out").mkdir(exist_ok=True)
(L / "out" / "plan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
