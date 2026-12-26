"""A01-DATA-001-H1 模範解答：同じ問いを、4 つのやり方で解く。

問い：ある月（"2026-08" のような文字）の、店舗ごとの売上（qty × price）の上位 n 店。
答え：[(store_id, 売上), …]（売上の大きい順。同じなら store_id の小さい順）
"""

import csv
from datetime import date
from pathlib import Path

import duckdb
import polars as pl


def month_range(month):
    """"2026-08" → (date(2026, 8, 1), date(2026, 9, 1))"""
    y, m = map(int, month.split("-"))
    return date(y, m, 1), date(y + (m == 12), m % 12 + 1, 1)


def _top(totals, n):
    return sorted(totals.items(), key=lambda x: (-x[1], x[0]))[:n]


def top_stores_python(csv_path, month, n=5):
    """標準ライブラリの csv で、1 行ずつ読む。"""
    totals = {}
    with open(csv_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["date"].startswith(month):
                s = int(row["store_id"])
                totals[s] = totals.get(s, 0) + int(row["qty"]) * int(row["price"])
    return _top(totals, n)


def _frame(path, lazy):
    p = Path(path)
    if p.suffix == ".parquet" or p.is_dir():
        src = str(p / "**/*.parquet") if p.is_dir() else str(p)
        return pl.scan_parquet(src, hive_partitioning=p.is_dir()) if lazy else pl.read_parquet(src, hive_partitioning=p.is_dir())
    opts = {"try_parse_dates": True}
    return pl.scan_csv(p, **opts) if lazy else pl.read_csv(p, **opts)


def top_stores_polars(path, month, n=5, lazy=True):
    """Polars で。lazy なら scan_*（必要な列と行だけを読む）、そうでなければ read_*（全部読んでから絞る）。"""
    lo, hi = month_range(month)
    q = (_frame(path, lazy)
         .filter((pl.col("date") >= lo) & (pl.col("date") < hi))
         .group_by("store_id")
         .agg((pl.col("qty").cast(pl.Int64) * pl.col("price")).sum().alias("sales"))
         .sort(["sales", "store_id"], descending=[True, False])
         .head(n))
    df = q.collect() if lazy else q
    return [(int(a), int(b)) for a, b in df.iter_rows()]


def top_stores_duckdb(path, month, n=5):
    """DuckDB の SQL で。CSV も Parquet も、ファイルのまま問い合わせる。"""
    p = Path(path)
    if p.is_dir():
        src = f"read_parquet('{p.as_posix()}/**/*.parquet', hive_partitioning = true)"
    elif p.suffix == ".parquet":
        src = f"read_parquet('{p.as_posix()}')"
    else:
        src = f"read_csv('{p.as_posix()}')"
    lo, hi = month_range(month)
    sql = f"""
        SELECT store_id, sum(qty::BIGINT * price) AS sales
        FROM {src}
        WHERE date >= DATE '{lo}' AND date < DATE '{hi}'
        GROUP BY store_id
        ORDER BY sales DESC, store_id
        LIMIT {n}"""
    with duckdb.connect() as con:
        return [(int(a), int(b)) for a, b in con.sql(sql).fetchall()]


def to_parquet(csv_path, out_path, compression="zstd", row_group_size=100_000, sort_by=None):
    """CSV を Parquet にする。sort_by があれば、その列で並べてから書く。書いたファイルのバイト数を返す。"""
    df = pl.read_csv(csv_path, try_parse_dates=True)
    if sort_by:
        df = df.sort(sort_by)
    df.write_parquet(out_path, compression=compression, row_group_size=row_group_size)
    return Path(out_path).stat().st_size
