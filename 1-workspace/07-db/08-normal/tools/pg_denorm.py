"""07-08 の実験：月ごと・地域ごと・分類ごとの売上を、3つの持ち方で比べる。

    python 07-db/pg.py start
    python 07-db/08-normal/tools/pg_denorm.py         # 2分ほど

1. 正規形のまま、毎回4つの表をつなぐ
2. 写して持つ（sales_flat：分類・地域・月を行ごとに持つ）
3. 集計を持つ（マテリアライズドビュー・トリガーで足していく集計表）
07-01 の表を n8 というスキーマに写して試す（07-01 の表は変えない）。結果は画面と out/denorm.json に出す。
"""

import json
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from pgsession import Session  # noqa: E402

SETUP = """
drop schema if exists n8 cascade;
create schema n8;
create table n8.stores as select * from stores;
alter table n8.stores add primary key (id);
create table n8.products as select id, name, category, price from products;
alter table n8.products add primary key (id);
create table n8.orders as select id, store_id, ordered_at from orders where status = 'paid';
alter table n8.orders add primary key (id);
create index on n8.orders (ordered_at);
-- 値段の履歴：どの品物も 2025-07-01 と 2026-04-01 に値上げした
create table n8.product_prices (
  product_id int not null references n8.products,
  valid_from date not null,
  valid_to date,                 -- この日の前日まで。NULL は今も有効
  price int not null,
  primary key (product_id, valid_from)
);
insert into n8.product_prices
select id, d.f, d.t, round(price * d.k)::int
from n8.products, (values (date '2024-01-01', date '2025-07-01', 0.80),
                          (date '2025-07-01', date '2026-04-01', 0.90),
                          (date '2026-04-01', null::date, 1.00)) d(f, t, k);
create table n8.order_items as
select i.order_id, i.line, i.product_id, i.qty, pp.price
from order_items i join n8.orders o on o.id = i.order_id
join n8.product_prices pp on pp.product_id = i.product_id
 and o.ordered_at::date >= pp.valid_from and (pp.valid_to is null or o.ordered_at::date < pp.valid_to);
alter table n8.order_items add primary key (order_id, line);
analyze;
"""

Q_NORM = """
select date_trunc('month', o.ordered_at) as month, s.region, p.category, sum(i.qty * i.price) as amount
from n8.order_items i
join n8.orders o on o.id = i.order_id
join n8.products p on p.id = i.product_id
join n8.stores s on s.id = o.store_id
where o.ordered_at >= '2026-01-01'
group by 1, 2, 3
"""

FLAT = """
create table n8.sales_flat as
select i.order_id, i.line, date_trunc('month', o.ordered_at) as month, o.store_id, s.region,
       i.product_id, p.category, i.qty, i.qty * i.price as amount
from n8.order_items i
join n8.orders o on o.id = i.order_id
join n8.products p on p.id = i.product_id
join n8.stores s on s.id = o.store_id;
alter table n8.sales_flat add primary key (order_id, line);
create index on n8.sales_flat (month);
analyze n8.sales_flat;
"""

Q_FLAT = """
select month, region, category, sum(amount) from n8.sales_flat where month >= '2026-01-01' group by 1, 2, 3
"""

SUMMARY = """
create table n8.sales_monthly (
  month timestamptz, region text, category text, amount bigint not null, qty bigint not null,
  primary key (month, region, category)
);
insert into n8.sales_monthly
select date_trunc('month', o.ordered_at), s.region, p.category, sum(i.qty * i.price), sum(i.qty)
from n8.order_items i join n8.orders o on o.id = i.order_id
join n8.products p on p.id = i.product_id join n8.stores s on s.id = o.store_id
group by 1, 2, 3;
create function n8.add_sale() returns trigger language plpgsql as $$
begin
  insert into n8.sales_monthly
  select date_trunc('month', o.ordered_at), s.region, p.category, new.qty * new.price, new.qty
  from n8.orders o join n8.stores s on s.id = o.store_id, n8.products p
  where o.id = new.order_id and p.id = new.product_id
  on conflict (month, region, category)
  do update set amount = n8.sales_monthly.amount + excluded.amount, qty = n8.sales_monthly.qty + excluded.qty;
  return new;
end $$;
"""

Q_SUMMARY = "select month, region, category, amount from n8.sales_monthly where month >= '2026-01-01'"


def one(s, sql):
    r = s.run(sql, timeout=900)
    if r.error:
        raise RuntimeError(f"{r.sqlstate} {r.error}\n{sql[:200]}")
    return r.rows


def ms(s, sql, n=5):
    """サーバーの中での実行の時間（EXPLAIN ANALYZE の Execution Time）の中央値。"""
    out = []
    for _ in range(n):
        rows = one(s, "explain (analyze, format json) " + sql)
        out.append(json.loads("".join(rows))[0]["Execution Time"])
    return round(statistics.median(out), 2)


def mb(s, rel):
    return round(int(one(s, f"select pg_total_relation_size('{rel}')")[0]) / 1024 / 1024, 1)


def insert_items(s, n, start):
    """n 件の注文の明細を入れる時間（秒）。注文は 1 件の新しい注文にまとめる。"""
    one(s, f"insert into n8.orders values ({start}, 1, '2026-12-20 12:00+09') on conflict do nothing")
    t0 = time.perf_counter()
    one(s, f"insert into n8.order_items select {start}, g, 1 + g % 300, 1, 500 from generate_series(1, {n}) g")
    return round(time.perf_counter() - t0, 3)


def main():
    s = Session("N")
    res = {}
    t0 = time.perf_counter()
    for stmt in [x for x in SETUP.split(";\n") if x.strip()]:
        one(s, stmt)
    res["setup_sec"] = round(time.perf_counter() - t0, 1)
    res["rows"] = {t: int(one(s, f"select count(*) from n8.{t}")[0]) for t in ("orders", "order_items", "products", "stores")}
    print(f"表を写しました：{res['rows']}")

    res["norm_ms"] = ms(s, Q_NORM)
    t0 = time.perf_counter()
    for stmt in [x for x in FLAT.split(";\n") if x.strip()]:
        one(s, stmt)
    res["flat_build_sec"] = round(time.perf_counter() - t0, 1)
    res["flat_ms"] = ms(s, Q_FLAT)
    t0 = time.perf_counter()
    one(s, "create materialized view n8.mv_monthly as " + Q_NORM.replace("where o.ordered_at >= '2026-01-01'", ""))
    one(s, "create unique index on n8.mv_monthly (month, region, category)")
    res["mv_build_sec"] = round(time.perf_counter() - t0, 1)
    res["mv_ms"] = ms(s, "select * from n8.mv_monthly where month >= '2026-01-01'")
    for kind in ("", "concurrently "):
        t0 = time.perf_counter()
        one(s, f"refresh materialized view {kind}n8.mv_monthly")
        res[f"mv_refresh{'_concurrently' if kind else ''}_sec"] = round(time.perf_counter() - t0, 2)
    t0 = time.perf_counter()
    for stmt in SUMMARY.split(";\ncreate function"):
        one(s, stmt if stmt.startswith("\ncreate table") or stmt.startswith("create table") else "create function" + stmt)
    res["summary_build_sec"] = round(time.perf_counter() - t0, 1)
    res["summary_ms"] = ms(s, Q_SUMMARY)
    res["same_answer"] = one(s, f"select count(*) from (({Q_NORM}) except ({Q_FLAT})) x")[0] == "0" and \
        one(s, f"select count(*) from (({Q_NORM}) except ({Q_SUMMARY})) x")[0] == "0"
    res["groups"] = int(one(s, f"select count(*) from ({Q_NORM}) x")[0])
    res["size_mb"] = {r: mb(s, f"n8.{r}") for r in ("order_items", "orders", "sales_flat", "mv_monthly", "sales_monthly")}

    # 書きこみの重さ：トリガーなし／あり
    res["insert_10k_sec"] = {"plain": insert_items(s, 10_000, 90_000_001)}
    one(s, "delete from n8.order_items where order_id = 90000001")        # 集計表と比べるので、トリガーの前の分は消す
    one(s, "create trigger add_sale after insert on n8.order_items for each row execute function n8.add_sale()")
    res["insert_10k_sec"]["with_summary_trigger"] = insert_items(s, 10_000, 90_000_002)
    res["summary_matches_after_insert"] = one(s, f"select count(*) from (({Q_NORM}) except ({Q_SUMMARY})) x")[0] == "0"
    res["flat_matches_after_insert"] = one(s, f"select count(*) from (({Q_NORM}) except ({Q_FLAT})) x")[0] == "0"
    res["mv_matches_after_insert"] = one(s, f"select count(*) from (({Q_NORM}) except "
                                            f"(select * from n8.mv_monthly where month >= '2026-01-01')) x")[0] == "0"

    # 集計表の1行に、書きこみが集まる（同じ月・地域・分類）
    a, b = Session("A"), Session("B")
    one(a, "begin")
    one(a, "insert into n8.order_items values (90000002, 20001, 1, 1, 500)")
    t0 = time.perf_counter()
    b.send("insert into n8.order_items values (90000002, 20002, 1, 1, 500)")
    first = b.wait(0.5)
    waited_while_open = first is None
    time.sleep(0.3)
    one(a, "commit")
    r = b.wait(10)
    res["hot_row"] = {"b_waited": waited_while_open, "b_sec": round(time.perf_counter() - t0, 2),
                      "b_other_group_sec": None}
    one(a, "begin")
    one(a, "insert into n8.order_items values (90000002, 20003, 1, 1, 500)")
    t0 = time.perf_counter()
    other = one(s, "select id from n8.products where category <> (select category from n8.products where id = 1) limit 1")[0]
    b.send(f"insert into n8.order_items values (90000002, 20004, {other}, 1, 500)")
    r = b.wait(5)
    res["hot_row"]["b_other_group_sec"] = round(time.perf_counter() - t0, 3) if r is not None else None
    one(a, "commit")
    # マテリアライズドビューの作り直しのあいだ、読めるか
    res["mv_read_during_refresh"] = {}
    for kind in ("", "concurrently "):
        one(a, "begin")
        one(a, f"refresh materialized view {kind}n8.mv_monthly")
        b.send("select count(*) from n8.mv_monthly")
        r = b.wait(0.5)
        res["mv_read_during_refresh"]["concurrently" if kind else "plain"] = "読めた" if r is not None else "待たされた"
        one(a, "rollback")
        if r is None:
            b.wait(10)
    a.close()
    b.close()

    # 分類を変えたら
    one(s, "update n8.products set category = 'drinks' where category = 'tea'")
    res["recategorize"] = {
        "flat_stale_rows": int(one(s, "select count(*) from n8.sales_flat f join n8.products p on p.id = f.product_id"
                                      " where f.category <> p.category")[0]),
        "summary_stale_groups": int(one(s, f"select count(*) from (({Q_NORM}) except ({Q_SUMMARY})) x")[0]),
    }
    t0 = time.perf_counter()
    one(s, "update n8.sales_flat f set category = p.category from n8.products p where p.id = f.product_id"
           " and f.category <> p.category")
    res["recategorize"]["fix_flat_sec"] = round(time.perf_counter() - t0, 2)

    # 値段の履歴：今の値段で過去を計算すると
    res["price_history"] = {
        "actual_2025": int(one(s, "select sum(i.qty * i.price) from n8.order_items i join n8.orders o on o.id = i.order_id"
                                  " where o.ordered_at >= '2025-01-01' and o.ordered_at < '2026-01-01'")[0]),
        "with_current_price_2025": int(one(s, "select sum(i.qty * p.price) from n8.order_items i join n8.orders o on o.id = i.order_id"
                                              " join n8.products p on p.id = i.product_id"
                                              " where o.ordered_at >= '2025-01-01' and o.ordered_at < '2026-01-01'")[0]),
    }
    out = HERE.parent / "out"
    out.mkdir(exist_ok=True)
    (out / "denorm.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
