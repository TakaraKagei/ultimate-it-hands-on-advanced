"""ホストで動かす（Docker の postgres:18 と、作業フォルダの .venv）：07-01 の測定を全部行い、explain.json に書く。

scenarios.py（学習者と同じ実験）のあと、山田さんの案の確かめ（索引の列の順・式の索引・書きこみの止まり方）を足す。
"""

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WS = ROOT / "1-workspace" / "07-db"
sys.path.insert(0, str(WS))
sys.path.insert(0, str(WS / "01-explain" / "tools"))
sys.path.insert(0, str(HERE.parent))
import scenarios  # noqa: E402
from pg import NAME, sql  # noqa: E402

import diagnose  # noqa: E402
import plan  # noqa: E402

scenarios.main()
res = json.loads((WS / "01-explain" / "out" / "results.json").read_text())
res["version"] = sql("show server_version")
res["sizes"] = dict(zip(["table", "indexes"], sql(
    "select pg_size_pretty(pg_relation_size('orders')), pg_size_pretty(pg_indexes_size('orders'))").split("\t")))
res["status_counts"] = dict(line.split("\t") for line in sql("select status, count(*) from orders group by 1 order by 1").splitlines())

plans = WS / "01-explain" / "out" / "plans"
res["diagnose"] = {f.stem: [(x.code, x.node) for x in diagnose.diagnose(plan.load(f))] for f in sorted(plans.glob("*.json"))}
st = plan.nodes(plan.load(plans / "campaign_stale.json"))
res["campaign_stale_removed_by_join_filter"] = st[1]["raw"]["Rows Removed by Join Filter"]
res["campaign_stale_self_ms"] = {f"{n['id']}:{n['type']}": round(n["self_ms"], 1) for n in st}

# 式の索引：timestamptz を date にする型変換は、時間帯の設定で結果が変わるので索引にできない
try:
    sql("create index orders_day on orders ((ordered_at::date))")
    res["expr_index"] = "ok"
except RuntimeError as e:
    res["expr_index"] = str(e).splitlines()[0]
try:
    sql("create index orders_day_tokyo on orders (((ordered_at at time zone 'Asia/Tokyo')::date))")
    res["expr_index_tokyo"] = "ok"
    p = json.loads(sql("explain (analyze, format json) " + scenarios.Q["day_func"]))[0]
    res["day_func_with_expr_index_ms"] = round(p["Execution Time"], 2)
    sql("drop index orders_day_tokyo")
except RuntimeError as e:
    res["expr_index_tokyo"] = str(e).splitlines()[0]

# 複合索引の列の順：等しい比べ（store_id）を先にすると、索引を読む量が少ない
sql("drop index orders_store_time")
order = {}
for cols in ("store_id, ordered_at", "ordered_at, store_id"):
    sql(f"create index ix_order on orders ({cols}); analyze orders")
    p = json.loads(sql("explain (analyze, buffers, format json) " + scenarios.Q["store_week"]))[0]
    idx = next(n for n in plan.nodes(p) if n["type"] == "Bitmap Index Scan")
    order[cols] = {"index_blocks": idx["raw"]["Shared Hit Blocks"] + idx["raw"]["Shared Read Blocks"],
                   "ms": round(p["Execution Time"], 2)}
    sql("drop index ix_order")
res["column_order"] = order
sql("create index orders_store_time on orders (store_id, ordered_at)")

# 索引を作っているあいだ、書きこみは待たされる（CONCURRENTLY なし）
holder = subprocess.Popen(["docker", "exec", "-i", NAME, "psql", "-U", "postgres", "-d", "komorebi", "-q"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
holder.stdin.write("begin; create index orders_total on orders (total); select pg_sleep(4); commit;\n")
holder.stdin.close()
time.sleep(2.5)
t = time.perf_counter()
try:
    sql("set lock_timeout = '1s'; insert into orders values (3000001, 1, null, now(), 500, 'paid')")
    res["insert_during_create_index"] = "ok"
except RuntimeError as e:
    res["insert_during_create_index"] = str(e).splitlines()[0]
res["insert_wait_sec"] = round(time.perf_counter() - t, 2)
holder.wait()
t = time.perf_counter()
sql("create index concurrently orders_total2 on orders (total)")
res["create_index_concurrently_sec"] = round(time.perf_counter() - t, 2)
sql("drop index orders_total; drop index orders_total2")

(HERE / "explain.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(res, ensure_ascii=False, indent=1))
