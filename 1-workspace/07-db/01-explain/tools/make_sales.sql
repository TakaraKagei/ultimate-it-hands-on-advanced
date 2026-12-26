-- 07-01 の練習データ：こもれびの店の売上（作りもの）。作り直すたびに同じ中身になる。
--   python 07-db/pg.py run 07-db/01-explain/tools/make_sales.sql      （30秒ほど）
drop table if exists order_items, orders, products, stores cascade;
select setseed(0.42);

create table stores (id int primary key, name text not null, region text not null);
insert into stores
select i, '店' || i, (array['北','東','中','西','南'])[1 + i % 5] from generate_series(1, 40) i;

create table products (id int primary key, name text not null, category text not null, price int not null);
insert into products
select i, '品' || i, (array['coffee','tea','food','sweets','goods'])[1 + i % 5], 200 + (i * 37) % 700
from generate_series(1, 300) i;

-- 注文：2年分・120万件。大きな店ほど注文が多い（店の番号が小さいほど多い）
create table orders (
  id bigint primary key,
  store_id int not null references stores,
  member_id int,
  ordered_at timestamptz not null,
  total int not null,
  status text not null
);
insert into orders
select i,
       1 + floor(power(random(), 1.6) * 40)::int,
       case when random() < 0.6 then 1 + floor(random() * 50000)::int end,
       timestamptz '2025-01-01 08:00+09' + (i / 1200000.0) * interval '729 days' + random() * interval '10 hours',
       0,
       case when random() < 0.97 then 'paid' when random() < 0.5 then 'cancelled' else 'refunded' end
from generate_series(1, 1200000) i;

create table order_items (
  order_id bigint not null references orders,
  line int not null,
  product_id int not null references products,
  qty int not null,
  price int not null,
  primary key (order_id, line)
);
insert into order_items
select o.id, l, 1 + floor(power(random(), 2) * 300)::int, 1 + floor(random() * 3)::int, 0
from orders o, generate_series(1, 1 + (o.id % 3)::int) l;
update order_items oi set price = p.price from products p where p.id = oi.product_id;
update orders o set total = s.t from (select order_id, sum(qty * price) t from order_items group by order_id) s
where s.order_id = o.id;

vacuum analyze;
select 'orders', count(*) from orders union all select 'order_items', count(*) from order_items;
