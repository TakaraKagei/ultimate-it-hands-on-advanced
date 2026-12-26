"""ホストで動かす：ロックの測定（ddl_probe.py）・書き移し（backfill_pg.py）と、山田さんの SQL を写した表で流した結果を migrate.json に書く。"""

import json
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace" / "07-db" / "06-migrate"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(WS / "tools"))
sys.path.insert(0, str(WS.parent))
import ddl_probe  # noqa: E402
import lint  # noqa: E402
from pgsession import Session  # noqa: E402

ddl_probe.main()
res = {"ddl": json.loads((WS / "out" / "ddl.json").read_text())}

target = WS / "backfill.py"
had = target.exists()
if not had:
    shutil.copy(HERE.parent / "backfill.py", target)
try:
    import backfill_pg
    backfill_pg.main()
finally:
    if not had:
        target.unlink()
res["backfill"] = json.loads((WS / "out" / "backfill.json").read_text())

# 山田さんの SQL
text = (WS / "review" / "yamada_migration.sql").read_text(encoding="utf-8")
body = "\n".join(line for line in text.splitlines() if not line.startswith("--"))
stmts = [s.strip() for s in body.split(";") if s.strip()]
res["review_lint"] = [(f.index, stmts[f.index].split("\n")[0][:60], f.code) for f in lint.lint(stmts, {"member_id": "integer"})]

s = Session("M")
s.run("drop table if exists orders_m; create table orders_m as select * from orders; alter table orders_m add primary key (id)")
nulls = int(s.run("select count(*) from orders_m where member_id is null").rows[0])
steps = []
for st in stmts:
    sql = re.sub(r"\borders\b", "orders_m", st).replace("orders_customer", "orders_m_customer")
    t0 = time.perf_counter()
    r = s.run(sql, timeout=900)
    steps.append({"sql": sql.split("\n")[0][:70], "sec": round(time.perf_counter() - t0, 3), "error": r.error})
cols = s.run("select string_agg(column_name, ',') from information_schema.columns where table_name = 'orders_m'").rows[0]
res["review_run"] = {"null_members": nulls, "steps": steps, "columns_after": cols}
s.run("rollback")
s.run("drop table if exists orders_m")
(HERE / "migrate.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps({k: res[k] for k in ("review_lint", "review_run")}, ensure_ascii=False, indent=1))
