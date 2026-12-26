-- 会員の番号の列 member_id を customer_id という名前にし、型も bigint に広げる。（山田）
-- アプリの新しい版（customer_id を使う）と同時に、12時のデプロイで流す。
-- デプロイは、サーバーを1台ずつ新しい版に入れかえる（ローリングデプロイ。全部で10分ほど）。
-- 途中で失敗しても戻せるように、全部を1つのトランザクションにした。

begin;

alter table orders rename column member_id to customer_id;

alter table orders alter column customer_id type bigint;

-- 会員でない注文は NULL なので、0 にしておく（NOT NULL にしたいので）
update orders set customer_id = 0 where customer_id is null;

alter table orders alter column customer_id set not null;

create index concurrently orders_customer on orders (customer_id);

commit;
