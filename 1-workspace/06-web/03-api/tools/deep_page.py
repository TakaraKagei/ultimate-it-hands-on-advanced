"""深いページほど遅くなるかを測る。SQLite に100万件の注文を入れ、offset とカーソルで同じ位置のページを取る。

    python3 tools/deep_page.py [--rows 1000000]
"""

import json
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import paging  # noqa: E402


def best(fn, n=5):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t0)
    return min(ts) * 1000


def main(*opts):
    o = list(opts)
    rows = int(o[o.index("--rows") + 1]) if "--rows" in o else 1_000_000
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, created REAL, store TEXT, total INTEGER)")
    db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)",
                   ((i, 1.7e9 + i // 3, f"store{i % 12:03d}", 500) for i in range(1, rows + 1)))
    db.execute("CREATE INDEX by_time ON orders (created, id)")
    out = []
    for depth in sorted({d for d in (0, 1_000, 10_000, 100_000, 500_000) if d < rows} | {rows - 20}):
        sql, p = paging.offset_sql(20, depth)
        t_off = best(lambda: db.execute(sql, p).fetchall())
        if depth:
            prev = db.execute("SELECT id, created FROM orders ORDER BY created DESC, id DESC LIMIT 1 OFFSET ?",
                              (depth - 1,)).fetchone()
            cur = paging.encode_cursor({"created": prev[1], "id": prev[0]})
        else:
            cur = None
        sql2, p2 = paging.keyset_sql(20, cur)
        same = [r[0] for r in db.execute(sql, p)] == [r[0] for r in db.execute(sql2, p2)][:20]
        t_key = best(lambda: db.execute(sql2, p2).fetchall())
        out.append({"depth": depth, "offset_ms": round(t_off, 3), "cursor_ms": round(t_key, 3), "same": same})
    print(json.dumps({"rows": rows, "sqlite": sqlite3.sqlite_version, "results": out}))


if __name__ == "__main__":
    main(*sys.argv[1:])
