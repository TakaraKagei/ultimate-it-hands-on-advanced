"""reports.sql の名前つきの問い合わせを1つ動かして表示する。

    python 07-db/03-window/tools/run_sql.py day_over_day            # 練習データ（SQLite）で
    python 07-db/03-window/tools/run_sql.py day_over_day --pg       # PostgreSQL の大きなデータで（bench.py で作る）
"""

import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))


def queries(path):
    """'-- name: 名前' の行で区切られた SQL を {名前: SQL} に。"""
    text = Path(path).read_text(encoding="utf-8")
    parts = re.split(r"^--\s*name:\s*(\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip().rstrip(";") for i in range(1, len(parts), 2)}


def main():
    name = sys.argv[1]
    sql_text = queries(HERE.parent / "reports.sql")[name]
    if "--pg" in sys.argv:
        from pg import sql
        t = time.perf_counter()
        out = sql(sql_text)
        print("\n".join(out.splitlines()[:30]))
        print(f"（{len(out.splitlines())} 行、{time.perf_counter() - t:.2f} 秒）")
    else:
        import sample_db
        db = sample_db.connect()
        cur = db.execute(sql_text)
        print("\t".join(c[0] for c in cur.description))
        for row in cur.fetchall():
            print("\t".join("" if v is None else str(v) for v in row))


if __name__ == "__main__":
    main()
