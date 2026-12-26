"""07-01 の実験：売上の画面の問い合わせを、手を入れながら測り、実行計画を out/plans/ に保存する。

    python 07-db/01-explain/tools/scenarios.py          # 1〜2分（データを作り直すところから）

PostgreSQL のコンテナ（07-db/pg.py）を使う。保存した計画は、plan.py と diagnose.py で読める。
"""

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pg import sql, start  # noqa: E402

OUT = HERE.parent / "out" / "plans"

Q = {
    "store_week": "select date_trunc('day', ordered_at at time zone 'Asia/Tokyo') as day, count(*), sum(total)"
                  " from orders where store_id = 7"
                  " and ordered_at >= '2026-12-18 00:00+09' and ordered_at < '2026-12-25 00:00+09'"
                  " group by 1 order by 1",
    "day_func": "select count(*), sum(total) from orders"
                " where (ordered_at at time zone 'Asia/Tokyo')::date = '2026-12-24'",
    "day_range": "select count(*), sum(total) from orders"
                 " where ordered_at >= '2026-12-24 00:00+09' and ordered_at < '2026-12-25 00:00+09'",
    "campaign": "select c.id, count(*), sum(o.total * c.rate / 100) from orders o"
                " join campaigns c on c.store_id = o.store_id and o.ordered_at >= c.starts and o.ordered_at < c.ends"
                " where o.status = 'pending' group by c.id",
    "all_sorted": "select id, total from orders order by total desc, id",
}

CAMPAIGNS = """
drop table if exists campaigns;
create table campaigns (id int primary key, store_id int not null, starts timestamptz not null,
                        ends timestamptz not null, rate int not null);
insert into campaigns
select i, 1 + i % 40, timestamptz '2025-01-01 00:00+09' + (i % 100) * interval '7 days',
       timestamptz '2025-01-01 00:00+09' + (i % 100) * interval '7 days' + interval '3 days', 5 + i % 10
from generate_series(1, 4000) i;
update campaigns set starts = '2026-12-24 00:00+09', ends = '2026-12-27 00:00+09' where id % 100 = 0;
analyze campaigns;
"""

# 新しいレジの注文（status = 'pending'）。統計を取り直す前に入る
NEW_REGISTER = """
alter table orders set (autovacuum_enabled = false);
insert into orders
select 2000000 + i, 1 + i % 40, null, timestamptz '2026-12-25 09:00+09' + i * interval '0.5 second', 900, 'pending'
from generate_series(1, 80000) i;
"""


def explain(name, query, pre=""):
    text = sql(f"{pre} explain (analyze, buffers, format json) {query}")
    plan = json.loads(text)
    (OUT / f"{name}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n")
    ms = plan[0]["Execution Time"]
    print(f"  {name:<22} {ms:>10.2f} ms   {plan[0]['Plan']['Node Type']}")
    return ms


def write_cost(n_indexes, rows=200000):
    """orders と同じ形の表に rows 件を入れる時間（索引の数を変えて）。"""
    cols = ["store_id", "member_id", "ordered_at", "total", "status", "(store_id, ordered_at)"]
    ddl = "drop table if exists orders_copy; create table orders_copy (like orders including defaults);" \
          "alter table orders_copy add primary key (id);"
    for i, c in enumerate(cols[:n_indexes]):
        ddl += f"create index orders_copy_{i} on orders_copy ({c.strip('()')});"
    sql(ddl)
    t = time.perf_counter()
    sql(f"insert into orders_copy select * from orders where id <= {rows}")
    sec = time.perf_counter() - t
    sql("drop table orders_copy")
    return round(sec, 2)


def main():
    start()
    OUT.mkdir(parents=True, exist_ok=True)
    print("データを作り直しています（1分ほど）…")
    sql((HERE / "make_sales.sql").read_text())
    res = {}
    print("1. 索引なし")
    res["store_week_before"] = explain("store_week_before", Q["store_week"])
    print("2. ordered_at に索引")
    sql("create index orders_ordered_at on orders (ordered_at)")
    res["store_week_time_index"] = explain("store_week_time_index", Q["store_week"])
    res["day_func"] = explain("day_func", Q["day_func"])
    res["day_range"] = explain("day_range", Q["day_range"])
    print("3. (store_id, ordered_at) に索引")
    sql("create index orders_store_time on orders (store_id, ordered_at)")
    res["store_week_after"] = explain("store_week_after", Q["store_week"])
    print("4. 統計が古いまま（新しいレジの注文 8万件）")
    sql(CAMPAIGNS)
    sql(NEW_REGISTER)
    res["campaign_stale"] = explain("campaign_stale", Q["campaign"])
    sql("analyze orders")
    res["campaign_analyzed"] = explain("campaign_analyzed", Q["campaign"])
    sql("alter table orders reset (autovacuum_enabled)")
    print("5. 並べ替えがメモリに入らない")
    res["sort_4mb"] = explain("sort_4mb", Q["all_sorted"], pre="set work_mem = '4MB';")
    res["sort_256mb"] = explain("sort_256mb", Q["all_sorted"], pre="set work_mem = '256MB';")
    print("6. 索引の数と、書きこみの時間（20万件）")
    res["write_sec"] = {n: write_cost(n) for n in (0, 2, 6)}
    for n, s in res["write_sec"].items():
        print(f"  主キー＋索引 {n} 個：{s} 秒")
    (OUT.parent / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(f"計画を保存しました：{OUT}")


if __name__ == "__main__":
    main()
