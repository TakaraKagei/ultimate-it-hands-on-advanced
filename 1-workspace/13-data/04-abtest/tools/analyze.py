"""自分の abtest.py・pitfalls.py で、A/B テストのデータを調べる。

    python 13-data/04-abtest/tools/analyze.py
"""

import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import abtest as T    # noqa: E402
import pitfalls as P  # noqa: E402

rows = T.load(L / "fixtures" / "ab_sessions.csv")
c = T.counts(rows)
print(f"人数：A {c['A'][1]:,}・B {c['B'][1]:,}。割り当ての検定（SRM）の p = {T.srm_p(c['A'][1], c['B'][1]):.3f}")
t = T.two_prop_test(*c["A"], *c["B"])
print(f"注文の割合：A {c['A'][0] / c['A'][1]:.2%}・B {c['B'][0] / c['B'][1]:.2%}")
print(f"  差 {t['diff'] * 100:+.2f} ポイント（95% 区間 {t['ci'][0] * 100:+.2f}〜{t['ci'][1] * 100:+.2f}）、p = {t['p']:.2g}")

print("\n1 日目から、その日までの合計で検定すると：")
for d in range(1, 15):
    cd = T.counts(rows, lambda r: r["day"] <= d)
    td = T.two_prop_test(*cd["A"], *cd["B"])
    print(f"  {d:2d} 日目まで：差 {td['diff'] * 100:+.2f} ポイント、p = {td['p']:.2g}")
print("日ごとの差：", " ".join(f"{x * 100:+.1f}" for _, x in P.daily_lift(rows)))
t4 = P.lift_after(rows, 4)
print(f"4 日目以降だけ：差 {t4['diff'] * 100:+.2f} ポイント（{t4['ci'][0] * 100:+.2f}〜{t4['ci'][1] * 100:+.2f}）、p = {t4['p']:.2g}")
print(f"+0.8 ポイントを見つけるのに要る人数（1 組）：{T.sample_size(0.10, 0.008):,}")

seg = P.segment_tests(rows)
ps = [p for _, _, p in seg]
print(f"\n{len(seg)} の組で検定：p < 0.05 は {sum(p < 0.05 for p in ps)} 組、Holm で直すと {sum(P.holm(ps))} 組")
for g, d, p in seg:
    if p < 0.05:
        print(f"  {g}：差 {d * 100:+.1f} ポイント、p = {p:.3f}")

ra = [r["revenue"] for r in rows if r["variant"] == "A" and r["converted"]]
rb = [r["revenue"] for r in rows if r["variant"] == "B" and r["converted"]]
lo, hi = T.bootstrap_diff_ci(ra, rb, n_boot=1000)
print(f"\n注文 1 件の金額：A {sum(ra) / len(ra):,.0f} 円・B {sum(rb) / len(rb):,.0f} 円。差の 95% 区間 {lo:+,.0f}〜{hi:+,.0f} 円")

print("\n本当の差がない実験を 2,000 回（少し時間がかかる）：")
fp = P.peeking_false_positive(n_sims=2000)
print(f"  最後にだけ検定：{fp['end']:.1%} が「差がある」。毎日のぞいて止める：{fp['peek']:.1%}")
