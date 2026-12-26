"""自分の columnar.py・layout.py で、同じ問いを 8 つのやり方で解き、時間とメモリを測る。

    python 13-data/01-fast/tools/make_sales.py      # 先に out/sales.csv を作る
    python 13-data/01-fast/tools/bench.py           # out/ に Parquet を作ってから測る（数分）

1 つのやり方ごとに、別のプロセスで動かす（使ったメモリの最大を、ほかと混ぜずに測るため）。
メモリは、ライブラリを読みこんだあとから増えた分。時間は、2 回目からはファイルが OS のキャッシュに載っている。
"""

import json
import resource
import subprocess
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
OUT = L / "out"
MONTH = "2026-08"

WAYS = [
    ("Python の csv", "python", "sales.csv", {}),
    ("Polars 全部読む（CSV）", "polars", "sales.csv", {"lazy": False}),
    ("Polars lazy（CSV）", "polars", "sales.csv", {"lazy": True}),
    ("DuckDB（CSV）", "duckdb", "sales.csv", {}),
    ("Polars lazy（Parquet）", "polars", "sales.parquet", {"lazy": True}),
    ("DuckDB（Parquet）", "duckdb", "sales.parquet", {}),
    ("DuckDB（店舗順の Parquet）", "duckdb", "sales_by_store.parquet", {}),
    ("DuckDB（月で分けた Parquet）", "duckdb", "sales_by_month", {}),
]


def child(kind, name, opts):
    sys.path.insert(0, str(L))
    import columnar
    fn = {"python": columnar.top_stores_python, "polars": columnar.top_stores_polars, "duckdb": columnar.top_stores_duckdb}[kind]
    unit = 1e6 if sys.platform == "darwin" else 1e3      # ru_maxrss は macOS ではバイト、Linux では KB
    base = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / unit
    times = []
    for _ in range(1 if kind == "python" else 5):          # 速いものは 5 回測って、いちばん速い回を使う
        t = time.perf_counter()
        ans = fn(OUT / name, MONTH, **opts)
        times.append(time.perf_counter() - t)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / unit
    print(json.dumps({"ms": round(min(times) * 1000, 1), "mem_mb": round(peak - base), "answer": ans}))


def prepare():
    sys.path.insert(0, str(L))
    import columnar
    import layout
    csv = OUT / "sales.csv"
    if not csv.exists():
        sys.exit("先に python 13-data/01-fast/tools/make_sales.py を実行してください")
    sizes = {"sales.csv": csv.stat().st_size}
    sizes["sales.parquet"] = columnar.to_parquet(csv, OUT / "sales.parquet")
    sizes["sales_by_store.parquet"] = columnar.to_parquet(csv, OUT / "sales_by_store.parquet", sort_by="store_id")
    sizes["sales_uncompressed.parquet"] = columnar.to_parquet(csv, OUT / "sales_uncompressed.parquet", compression="uncompressed")
    n = layout.write_partitioned(csv, OUT / "sales_by_month")
    sizes["sales_by_month"] = sum(p.stat().st_size for p in (OUT / "sales_by_month").rglob("*.parquet"))
    print("ファイルの大きさ：")
    for k, v in sizes.items():
        print(f"  {k:28s}{v / 1e6:8.1f} MB" + (f"（{n} ファイル）" if k == "sales_by_month" else ""))
    for name in ("sales.parquet", "sales_by_store.parquet"):
        g = layout.row_groups(OUT / name)
        lo, hi = MONTH + "-01", MONTH + "-32"
        print(f"  {name}：行グループ {len(g)} 個のうち、{MONTH} で飛ばせるもの {layout.skippable(g, lo, hi)} 個。"
              f"読む行 {layout.rows_to_read(g, lo, hi):,}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        child(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]))
        sys.exit()
    prepare()
    print(f"\n{MONTH} の店舗ごとの売上の上位 5 店：")
    first = None
    for label, kind, name, opts in WAYS:
        r = json.loads(subprocess.run([sys.executable, __file__, "--child", kind, name, json.dumps(opts)],
                                      capture_output=True, text=True, check=True).stdout)
        first = first or r["answer"]
        same = "同じ" if r["answer"] == first else "違う！"
        print(f"  {label:30s}{r['ms']:9.1f} ms{r['mem_mb']:7d} MB  答え：{same}")
    print(f"\n答え：{first}")
