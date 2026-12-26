"""A01-DATA-001-H2 模範解答：Parquet の中を見て、読まずに済むところを数える。"""

from pathlib import Path

import duckdb


def _meta(path, sql):
    with duckdb.connect() as con:
        return con.sql(sql.format(src=f"parquet_metadata('{Path(path).as_posix()}')")).fetchall()


def row_groups(path, column="date"):
    """行グループごとの [(row_group_id, 行の数, その列の最小, 最大)]（最小・最大は文字のまま）。"""
    rows = _meta(path, f"""SELECT row_group_id, row_group_num_rows, stats_min_value, stats_max_value
                           FROM {{src}} WHERE path_in_schema = '{column}' ORDER BY row_group_id""")
    return [(int(a), int(b), c, d) for a, b, c, d in rows]


def skippable(groups, lo, hi):
    """[lo, hi) と重ならない行グループの数（最小・最大だけを見て、読まずに飛ばせる）。lo・hi は文字。"""
    return sum(1 for _, _, mn, mx in groups if mx < lo or mn >= hi)


def bytes_by_column(path):
    """列ごとの、圧縮後のバイト数 {列: バイト}（大きい順）。"""
    rows = _meta(path, "SELECT path_in_schema, sum(total_compressed_size) FROM {src} GROUP BY 1 ORDER BY 2 DESC")
    return {a: int(b) for a, b in rows}


def column_share(path, columns):
    """columns の列が、全体の圧縮後のバイトに占める割合（小数 4 桁）。"""
    b = bytes_by_column(path)
    return round(sum(b[c] for c in columns) / sum(b.values()), 4)


def write_partitioned(csv_path, out_dir):
    """月ごとのフォルダ（month=2026-01 など）に分けて、Parquet で書く。できたファイルの数を返す。"""
    out = Path(out_dir)
    with duckdb.connect() as con:
        con.sql(f"""COPY (SELECT *, strftime(date, '%Y-%m') AS month FROM read_csv('{Path(csv_path).as_posix()}'))
                    TO '{out.as_posix()}' (FORMAT parquet, PARTITION_BY (month), OVERWRITE_OR_IGNORE)""")
    return len(list(out.glob("month=*/*.parquet")))


def rows_to_read(groups, lo, hi):
    """飛ばせない行グループの行の数の合計（最小・最大で飛ばしたあと、実際に読む行）。"""
    return sum(n for _, n, mn, mx in groups if not (mx < lo or mn >= hi))
