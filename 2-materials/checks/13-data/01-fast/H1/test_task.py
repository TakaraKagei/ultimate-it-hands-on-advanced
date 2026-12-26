"""A01-DATA-001-H1 のチェック内容。"""

import tempfile
from datetime import date
from pathlib import Path

from helpers import TARGET, load

CSV = TARGET / "fixtures" / "sales_small.csv"
AUG = [(50, 47160), (90, 35860), (56, 35110), (45, 30310), (119, 29880)]


def test_1_月の範囲():
    c = load("columnar")
    assert c.month_range("2026-08") == (date(2026, 8, 1), date(2026, 9, 1))
    assert c.month_range("2026-12") == (date(2026, 12, 1), date(2027, 1, 1))


def test_2_Pythonとpolars():
    c = load("columnar")
    assert c.top_stores_python(CSV, "2026-08") == AUG
    assert c.top_stores_polars(CSV, "2026-08") == AUG
    assert c.top_stores_polars(CSV, "2026-08", lazy=False) == AUG
    assert c.top_stores_python(CSV, "2026-12", n=3) == c.top_stores_polars(CSV, "2026-12", n=3)


def test_3_DuckDB():
    c = load("columnar")
    assert c.top_stores_duckdb(CSV, "2026-08") == AUG
    assert c.top_stores_duckdb(CSV, "2026-02", n=10) == c.top_stores_python(CSV, "2026-02", n=10)


def test_4_Parquetにしても同じ答え():
    c = load("columnar")
    with tempfile.TemporaryDirectory() as d:
        pq = Path(d) / "s.parquet"
        size = c.to_parquet(CSV, pq, row_group_size=2000)
        assert size == pq.stat().st_size and size < CSV.stat().st_size / 4
        assert c.top_stores_duckdb(pq, "2026-08") == AUG
        assert c.top_stores_polars(pq, "2026-08") == AUG
