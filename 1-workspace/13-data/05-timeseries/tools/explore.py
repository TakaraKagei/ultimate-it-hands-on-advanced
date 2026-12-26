"""自分の decompose.py・forecast.py で、毎日の注文数を調べる。

    python 13-data/05-timeseries/tools/explore.py
"""

import sys
from datetime import date
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import decompose as D  # noqa: E402
import forecast as F   # noqa: E402

ds, xs = D.load(L / "fixtures" / "daily_orders.csv")
print(f"{ds[0]}〜{ds[-1]}：{len(xs)} 日")
print("自己相関（ずらす日数 1〜14）：", " ".join(f"{a:.2f}" for a in D.acf(xs, 14)[1:]))
r = D.decompose(xs, 7, "multiplicative")
print("曜日の波（月〜日）：", " ".join(f"{p:.3f}" for p in r["pattern"]))

print("\n12 月 1〜25 日と、11 月 1〜25 日の比：")
adj = D.seasonally_adjust(xs, r["seasonal"], "multiplicative")
for y in (2024, 2025, 2026):
    a, b = (date(y, 12, 1), date(y, 12, 25)), (date(y, 11, 1), date(y, 11, 25))
    raw = D.window_sum(ds, xs, *a) / D.window_sum(ds, xs, *b) - 1
    sa = D.window_sum(ds, adj, *a) / D.window_sum(ds, adj, *b) - 1
    print(f"  {y}：そのまま {raw:+.1%}、曜日の波を外すと {sa:+.1%}")

dec, nov = (date(2026, 12, 1), date(2026, 12, 25)), (date(2026, 11, 1), date(2026, 11, 25))
print("\n前の年と比べた伸び（364 日前と比べる）：")
print(f"  12 月 {F.yoy_growth(ds, xs, *dec):+.1%}、11 月 {F.yoy_growth(ds, xs, *nov):+.1%}")
print(f"  キャンペーンの効果の見積もり：{F.campaign_effect(ds, xs, dec, nov):+.1%}"
      f"（365 日前と比べると {F.campaign_effect(ds, xs, dec, nov, lag=365):+.1%}）")
p25 = F.campaign_effect(ds, xs, (date(2025, 12, 1), date(2025, 12, 25)), (date(2025, 11, 1), date(2025, 11, 25)))
print(f"  キャンペーンのない 2025 年で同じ計算をすると：{p25:+.1%}")

an = F.robust_anomalies(r["remainder"])
print(f"\n外れた日（残りが、中央値から MAD の 3.5 倍より外れた日）：{len(an)} 日")
for i in an:
    print(f"  {ds[i]}（{'月火水木金土日'[ds[i].weekday()]}）：{xs[i]:,} 件、残り {r['remainder'][i]:.3f}")
i = ds.index(date(2026, 3, 14))
r2 = D.decompose(F.fill_from_neighbors(xs, [i]), 7, "multiplicative")
an2 = F.robust_anomalies(r2["remainder"])
print(f"障害の日（{ds[i]}）を前後の週の平均で置きかえてから分けると：{len(an2)} 日")
print("  ", " ".join(str(ds[j]) for j in an2))

n = ds.index(date(2026, 11, 30)) + 1
origins = list(range(n - 7 * 20, n - 13, 7))
print(f"\n14 日先の予測を、{len(origins)} 回試す（{ds[origins[0]]}〜{ds[origins[-1]]} から）：")
for name, fn in (("最後の値のまま", F.naive), ("1 週前の同じ曜日", lambda x, h: F.seasonal_naive(x, 7, h)),
                 ("364 日前の同じ曜日", lambda x, h: F.seasonal_naive(x, 364, h)), ("曜日の波 ＋ 直線", F.weekday_trend)):
    mae, mape = F.backtest(xs, fn, 14, origins)
    print(f"  {name}：平均の誤差 {mae:,.0f} 件（{mape:.1%}）")
