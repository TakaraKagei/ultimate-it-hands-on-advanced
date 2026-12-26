"""A01-DATA-001-H2 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import TARGET, load

CSV = TARGET / "fixtures" / "sales_small.csv"


def parquet(d, **kw):
    pq = Path(d) / "s.parquet"
    load("columnar").to_parquet(CSV, pq, row_group_size=2000, **kw)
    return pq


def test_1_行グループ():
    lay = load("layout")
    with tempfile.TemporaryDirectory() as d:
        g = lay.row_groups(parquet(d))
        assert len(g) == 10
        assert g[0] == (0, 2000, "2026-01-01", "2026-02-18") and g[-1][3] == "2026-12-31"


def test_2_飛ばせる行グループ():
    lay = load("layout")
    with tempfile.TemporaryDirectory() as d:
        g = lay.row_groups(parquet(d))
        assert lay.skippable(g, "2026-08-01", "2026-09-01") == 8
        assert lay.rows_to_read(g, "2026-08-01", "2026-09-01") == 4000
    with tempfile.TemporaryDirectory() as d:
        g = lay.row_groups(parquet(d, sort_by="store_id"))
        assert lay.skippable(g, "2026-08-01", "2026-09-01") == 0, "店舗の順に並べると、日付では飛ばせない"
        assert lay.skippable(lay.row_groups(Path(d) / "s.parquet", "store_id"), "100", "999") == 0


def test_3_列ごとの大きさ():
    lay = load("layout")
    with tempfile.TemporaryDirectory() as d:
        b = lay.bytes_by_column(parquet(d))
        assert list(b)[0] == "member_id" and list(b)[-1] == "date"
        assert set(b) == {"date", "store_id", "store_name", "category", "item_id", "qty", "price", "member_id"}
        assert lay.column_share(Path(d) / "s.parquet", ["date", "store_id", "qty", "price"]) == 0.3123


def test_4_月で分ける():
    lay, c = load("layout"), load("columnar")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "by_month"
        assert lay.write_partitioned(CSV, out) == 12
        assert (out / "month=2026-08").is_dir()
        assert c.top_stores_duckdb(out, "2026-08") == c.top_stores_python(CSV, "2026-08")
