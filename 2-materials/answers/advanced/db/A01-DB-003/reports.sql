-- A01-DB-003-H1 の模範解答。SQLite（3.25 以上）と PostgreSQL のどちらでも動く書き方。

-- name: day_over_day
with cal as (
  select day, lag(day) over (order by day) as prev_day from calendar
),
filled as (
  select s.id as store_id, c.day, c.prev_day, coalesce(d.sales, 0) as sales
  from stores s
  cross join cal c
  left join daily_sales d on d.store_id = s.id and d.day = c.day
)
select f.store_id, f.day, f.sales,
       p.sales as prev_sales,
       round(100.0 * (f.sales - p.sales) / nullif(p.sales, 0), 1) as diff_pct
from filled f
left join filled p on p.store_id = f.store_id and p.day = f.prev_day
order by f.store_id, f.day;

-- name: moving_avg_7
with filled as (
  select s.id as store_id, c.day, coalesce(d.sales, 0) as sales
  from stores s
  cross join calendar c
  left join daily_sales d on d.store_id = s.id and d.day = c.day
)
select store_id, day, sales,
       round(avg(sales) over (partition by store_id order by day
                              rows between 6 preceding and current row), 1) as avg7
from filled
order by store_id, day;

-- name: top3_products
with ranked as (
  select store_id, product, qty,
         row_number() over (partition by store_id order by qty desc, product) as rn
  from product_sales
)
select store_id, product, qty, rn
from ranked
where rn <= 3
order by store_id, rn;

-- name: abc
with totals as (
  select product, sum(qty) as qty from product_sales group by product
),
cum as (
  select product, qty,
         100.0 * sum(qty) over (order by qty desc, product rows between unbounded preceding and current row)
               / sum(qty) over () as share
  from totals
)
select product, qty, round(share, 1) as cum_pct,
       case when share <= 70 then 'A' when share <= 90 then 'B' else 'C' end as class
from cum
order by qty desc, product;

-- name: chain
with recursive tree as (
  select id, name, 0 as depth, name as path from staff where manager_id is null
  union all
  select s.id, s.name, t.depth + 1, t.path || ' > ' || s.name
  from staff s
  join tree t on s.manager_id = t.id
)
select id, name, depth, path
from tree
order by id;
