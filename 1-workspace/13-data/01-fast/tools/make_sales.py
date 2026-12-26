"""13-01 の売上データを作る（作り物）。全店舗の 1 年分の、注文の明細。

    python 13-data/01-fast/tools/make_sales.py                  # out/sales.csv（500 万行、約 270 MB）
    python 13-data/01-fast/tools/make_sales.py --rows 200000    # 小さく試す
    python 13-data/01-fast/tools/make_sales.py --small          # fixtures/sales_small.csv（2 万行）を作り直す

列：date（日付）, store_id, store_name, category, item_id, qty, price（円）, member_id（会員でなければ空）
並び順は、時刻の順（店舗がまざる）。
"""

import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

L = Path(__file__).resolve().parent.parent
CATS = ["コーヒー", "紅茶", "ジュース", "サンド", "ケーキ", "焼き菓子", "豆", "グッズ"]
PRICE = [450, 420, 380, 520, 480, 260, 1600, 1200]
WEIGHT = [0.34, 0.12, 0.08, 0.14, 0.12, 0.12, 0.05, 0.03]


def make(rows, seed=13):
    rng = np.random.default_rng(seed)
    n_store = 120
    store_w = rng.lognormal(0, 0.5, n_store)
    store_w /= store_w.sum()
    days = np.arange(365)
    season = 1 + 0.25 * np.cos((days - 200) / 365 * 2 * np.pi) + 0.15 * (np.array([date(2026, 1, 1).toordinal() + d for d in days]) % 7 >= 5)
    day = np.sort(rng.choice(days, size=rows, p=season / season.sum()))
    store = rng.choice(n_store, size=rows, p=store_w)
    cat = rng.choice(len(CATS), size=rows, p=WEIGHT)
    price = np.array(PRICE)[cat] + rng.integers(0, 5, rows) * 10
    member = np.where(rng.random(rows) < 0.4, rng.integers(1, 300000, rows), -1)
    df = pl.DataFrame({
        "date": pl.Series(day + (date(2026, 1, 1) - date(1970, 1, 1)).days, dtype=pl.Int32).cast(pl.Date),
        "store_id": store.astype(np.int16) + 1,
        "store_name": [f"店舗{i + 1:03d}" for i in store],
        "category": np.array(CATS)[cat],
        "item_id": (cat * 1000 + rng.integers(0, 40, rows)).astype(np.int32),
        "qty": rng.choice([1, 1, 1, 1, 2, 2, 3], size=rows).astype(np.int8),
        "price": price.astype(np.int32),
        "member_id": pl.Series(member).replace(-1, None),
    })
    return df


if __name__ == "__main__":
    if "--small" in sys.argv:
        make(20000, seed=7).write_csv(L / "fixtures" / "sales_small.csv")
        print("fixtures/sales_small.csv を作りました")
    else:
        rows = int(sys.argv[sys.argv.index("--rows") + 1]) if "--rows" in sys.argv else 5_000_000
        (L / "out").mkdir(exist_ok=True)
        df = make(rows)
        df.write_csv(L / "out" / "sales.csv")
        print(f"out/sales.csv：{rows:,} 行、{(L / 'out' / 'sales.csv').stat().st_size / 1e6:.0f} MB")
