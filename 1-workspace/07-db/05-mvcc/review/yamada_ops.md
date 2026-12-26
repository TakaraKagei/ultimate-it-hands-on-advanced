# データベースの運用メモ（山田）

最近、在庫の画面と夜の集計が遅いので、調べて次のようにしました。

## いまの様子（12月26日 23時に見た値）

| 表 | 行の数 | n_dead_tup | 大きさ | 最後の自動 VACUUM |
|---|---|---|---|---|
| stock | 4,800 | 2,310,000 | 412 MB | 12月3日 |
| orders | 1,280,000 | 95,000 | 156 MB | 12月3日 |

- `pg_stat_activity` を見ると、`idle in transaction` の接続が 30 本ある。いちばん古いものは 9 時間前から
- stock の表は、店の端末から毎秒 300 回ほど `update stock set qty = …, updated_at = now() where …` が来る

## したこと・考えたこと

1. 夜の集計バッチは、数字がずれないように `begin isolation level repeatable read` で始め、店ごとに4時間かけて集計している。途中で確定するとずれるので、このままにする。
2. 昼に autovacuum が動くと重いので、12月3日に、全部の表で止めた（`autovacuum_enabled = off`）。
3. stock が 412 MB に膨らんだので、毎日 12 時（昼の山）に `vacuum full stock` を流すことにした。
4. `idle in transaction` の接続は、何もしていないので問題ない。
5. 更新の新しい順に並べたいので、`updated_at` に索引を付けた。
6. PostgreSQL は MVCC なので、読む人と書く人がぶつからない。だから在庫を同時に減らしても、ロックのことは考えなくてよい。
