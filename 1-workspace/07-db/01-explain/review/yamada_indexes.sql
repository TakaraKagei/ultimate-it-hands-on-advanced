-- 売上の画面が遅いので、orders のよく使う列に全部索引を付けます。
-- 索引は多いほど速くなるはずなので、念のため多めにしました。
-- 営業中（10時）に本番で流します。（山田）

create index orders_id on orders (id);
create index orders_store on orders (store_id);
create index orders_member on orders (member_id);
create index orders_time on orders (ordered_at);
create index orders_total on orders (total);
create index orders_status on orders (status);
create index orders_time_store on orders (ordered_at, store_id);
create index orders_day on orders ((ordered_at::date));
create index order_items_order on order_items (order_id);
