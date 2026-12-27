"""自分の compare.py・adr.py で、こもれびの日の注文の設計を選び、ADR を確かめる。

    python 16-arch/09-design/tools/run_design.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import adr  # noqa: E402
import compare  # noqa: E402

F = L / "fixtures"
nfr = json.loads((F / "nfr.json").read_text(encoding="utf-8"))
data = json.loads((F / "options.json").read_text(encoding="utf-8"))
opts, weights = data["options"], data["weights"]
out = {"options": {}}

print("== 1. 要件を見ずに、重みの点だけで比べると")
for name, s in compare.score(opts, weights):
    print(f"  {s:.2f}  {name}")
out["score_all"] = compare.score(opts, weights)

print("\n== 2. 要件で絞る")
for name, o in opts.items():
    a = compare.availability(o["availability"])
    bad = compare.check(o, nfr)
    out["options"][name] = {"availability": a, "bad": bad}
    print(f"  {name:<20} 可用性 {100 * a:.3f}%・{'満たす' if not bad else '満たさない：' + '・'.join(bad)}")
pick, ranking, rejected = compare.decide(opts, nfr, weights)
out["pick"], out["ranking"] = pick, ranking
print(f"  → 残った案：{', '.join(f'{n}（{s:.2f}）' for n, s in ranking)}。選ぶのは「{pick}」")

print("\n== 3. 重みがどれだけ変わると、1 位と 2 位が同じ点になるか（いまの重み：" + "・".join(f"{c} {w}" for c, w in weights.items()) + "）")
out["flip"] = {}
if len(ranking) >= 2:
    a, b = opts[ranking[0][0]], opts[ranking[1][0]]
    for c in weights:
        w = compare.flip_weight(a, b, weights, c)
        out["flip"][c] = w
        print(f"  {c:<6} " + (f"{w:.2f} で同じ点になる（いま {weights[c]}）" if w is not None else "どう変えても同じ点にならない"))

print("\n== 4. ADR を確かめる（fixtures/adr）")
probs = adr.lint_all(F / "adr")
out["adr"] = probs
for name, p in probs.items():
    print(f"  {name}")
    for x in p:
        print(f"    - {x}")
print(f"  問題のある ADR：{len(probs)} / {len(list((F / 'adr').glob('*.md')))}")
print("\n" + adr.index(F / "adr"))
(L / "out").mkdir(exist_ok=True)
(L / "out" / "design.json").write_text(json.dumps(out, ensure_ascii=False))
