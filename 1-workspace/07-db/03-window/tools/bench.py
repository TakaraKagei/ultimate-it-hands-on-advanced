"""PostgreSQL の大きなデータで、ウィンドウ関数と、使わない書き方を比べる。

    python 07-db/03-window/tools/bench.py          # 1〜2分

07-01 の売上のデータ（orders）から、練習データと同じ形の表を作る（なければ make_sales.sql を流す）。
あなたの reports.sql があれば、それも測る。結果は out/bench.json にも書く。
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pg import sql, start  # noqa: E402

BUILD = """
drop table if exists calendar, daily_sales, product_sales, staff cascade;
create table calendar as
  select d::date as day from generate_series(date '2025-01-01', date '2026-12-31', interval '1 day') d;
alter table calendar add primary key (day);
create table daily_sales as
  select store_id, (ordered_at at time zone 'Asia/Tokyo')::date as day, sum(total)::int as sales
  from orders where status = 'paid' group by 1, 2;
alter table daily_sales add primary key (store_id, day);
create table product_sales as
  select o.store_id, p.name as product, sum(oi.qty)::int as qty
  from orders o join order_items oi on oi.order_id = o.id join products p on p.id = oi.product_id
  group by 1, 2;
alter table product_sales add primary key (store_id, product);
create table staff (id int primary key, name text not null, manager_id int);
insert into staff select i, '社員' || i, case when i = 1 then null else (i + 1) / 3 end from generate_series(1, 3000) i;
analyze calendar, daily_sales, product_sales, staff;
"""

NAIVE = {
    "running_total/window": "select store_id, day, sum(sales) over (partition by store_id order by day) from daily_sales",
    "running_total/self_join": "select a.store_id, a.day, sum(b.sales) from daily_sales a join daily_sales b"
                               " on b.store_id = a.store_id and b.day <= a.day group by a.store_id, a.day",
    "top3/window": "select * from (select store_id, product, qty, row_number() over (partition by store_id"
                   " order by qty desc, product) rn from product_sales) t where rn <= 3",
    "top3/correlated": "select store_id, product, qty from product_sales p where (select count(*) from product_sales q"
                       " where q.store_id = p.store_id and (q.qty > p.qty or (q.qty = p.qty and q.product < p.product))) < 3",
    "moving_avg/window": "select store_id, day, avg(sales) over (partition by store_id order by day"
                         " rows between 6 preceding and current row) from daily_sales",
    "moving_avg/correlated": "select store_id, day, (select avg(b.sales) from daily_sales b where b.store_id = a.store_id"
                             " and b.day between a.day - 6 and a.day) from daily_sales a",
}

# 既定の枠（RANGE）：同じ日の行は「ピア」になり、同じ累計になる
PEERS = """
with t as (select id, (ordered_at at time zone 'Asia/Tokyo')::date as day, total from orders
           where store_id = 1 and ordered_at >= '2026-12-24 00:00+09' and ordered_at < '2026-12-25 00:00+09')
select count(*) as rows_on_day,
       count(distinct range_sum) as distinct_range_sums,
       count(distinct rows_sum) as distinct_rows_sums
from (select sum(total) over (order by day) as range_sum,
             sum(total) over (order by day rows between unbounded preceding and current row) as rows_sum from t) x
"""


def timed(q, repeat=3):
    """サーバーの中での実行の時間（EXPLAIN ANALYZE の Execution Time、いちばん短い回）と、行の数。"""
    best = None
    for _ in range(repeat):
        plan = json.loads(sql("explain (analyze, format json) " + q))[0]
        ms = plan["Execution Time"]
        best = ms if best is None else min(best, ms)
    return round(best, 1), int(plan["Plan"]["Actual Rows"])


def main():
    start()
    if sql("select to_regclass('orders') is not null") != "t":
        print("orders がないので、07-01 のデータを作ります…")
        sql((HERE.parents[1] / "01-explain" / "tools" / "make_sales.sql").read_text())
    print("表を作っています…")
    sql(BUILD)
    res = {"sizes": dict(zip(["daily_sales", "product_sales", "staff"], map(int, sql(
        "select (select count(*) from daily_sales), (select count(*) from product_sales), (select count(*) from staff)"
    ).split("\t")))), "naive": {}, "mine": {}}
    print(f"  {res['sizes']}")
    for name, q in NAIVE.items():
        ms, n = timed(q, repeat=1 if "self_join" in name or "correlated" in name else 3)
        res["naive"][name] = {"ms": ms, "rows": n}
        print(f"  {name:<26} {ms:>10,.1f} ms  {n:>6} 行")
    res["peers"] = dict(zip(["rows_on_day", "distinct_range_sums", "distinct_rows_sums"], map(int, sql(PEERS).split("\t"))))
    print(f"  同じ日の行の累計（RANGE／ROWS）：{res['peers']}")
    mine = HERE.parent / "reports.sql"
    if mine.exists():
        text = mine.read_text(encoding="utf-8")
        parts = re.split(r"^--\s*name:\s*(\w+)\s*$", text, flags=re.M)
        for i in range(1, len(parts), 2):
            try:
                ms, n = timed(parts[i + 1].strip().rstrip(";"))
                res["mine"][parts[i]] = {"ms": ms, "rows": n}
                print(f"  あなたの {parts[i]:<16} {ms:>8,.1f} ms  {n:>6} 行")
            except RuntimeError as e:
                res["mine"][parts[i]] = {"error": str(e).splitlines()[0]}
                print(f"  あなたの {parts[i]}：エラー {str(e).splitlines()[0]}")
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "bench.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
