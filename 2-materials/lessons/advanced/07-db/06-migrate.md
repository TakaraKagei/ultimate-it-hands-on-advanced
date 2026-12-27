---
id: A01-DB-006
title: 止めずに表を変える（列の名前を変えたい）
level: 上級
area: データベース
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  postgresql: "18.7"
  python: "3.14"
sources:
  - title: "PostgreSQL 18 文書：ALTER TABLE（ロックと書き直し）"
    url: "https://www.postgresql.org/docs/18/sql-altertable.html"
  - title: "PostgreSQL 18 文書：CREATE INDEX（CONCURRENTLY）"
    url: "https://www.postgresql.org/docs/18/sql-createindex.html"
  - title: "PostgreSQL 18 文書：Explicit Locking（表のロックの種類）"
    url: "https://www.postgresql.org/docs/18/explicit-locking.html"
  - title: "PostgreSQL 18 文書：Client Connection Defaults（lock_timeout）"
    url: "https://www.postgresql.org/docs/18/runtime-config-client.html"
---

# 止めずに表を変える（列の名前を変えたい）

## このページでできるようになること

- 表を変える文ごとに、取るロック・表の書き直し・表を全部読むかを測り、お店を止める文を見分けられる
- 列の名前や型を変えるとき、アプリの古い版と新しい版が同時に動いても壊れない段階の手順を組み立てられる
- 大きな表の書き移しを小さく分けて流し、かかる時間を見積もれる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/06-migrate/tools/ddl_probe.py` | 最初からある。表を変える文ごとに、ロック・書き直し・時間を測る |
| `07-db/06-migrate/tools/backfill_pg.py` | 最初からある。あなたの backfill.py で、新しい列に値を書き移す |
| `07-db/06-migrate/tools/lint_file.py` | 最初からある。SQL のファイルを、あなたの lint.py で検査する |
| `07-db/06-migrate/fixtures/ddl.json` | 最初からある。ddl_probe.py で測った結果（チェックが使う） |
| `07-db/06-migrate/review/yamada_migration.sql` | 最初からある（`A01-DB-006-R1`で調べる） |
| `07-db/06-migrate/lint.py` | 自分で作る（`A01-DB-006-H1`） |
| `07-db/06-migrate/backfill.py` | 自分で作る（`A01-DB-006-H2`） |

## 案件の場面

!!! case "相談　会員の番号の列の名前を変えたい"

    **店長より：**
    ポイントのサービスを始めるので、注文の `member_id` を `customer_id` という名前にしたいそうです。お店は 24 時間ネットで注文を受けているので、止めたくありません。

    **北村CTOより：**
    `alter table` の1行で名前は変えられます。でも、ロックの待ちでお店が止まったり、古い版のアプリが壊れたりします。どの文がどれだけ重いかを測ってから、手順を組みましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    営業しながら、店の棚を新しくします。

    - 古い棚の横に新しい棚を組み立てる（列を足す）
    - カップを1トレーずつ運ぶ。全部を一度に運ぶと、そのあいだお客さんに出せない（少しずつ書き移す）
    - 店員みんなが新しい棚を使うようになってから、古い棚を片づける（古い列を消す）

    **例えが合わないところ：** 店の棚なら、運んでいる途中でも両方の棚を見られます。データベースでは、表を変える文の多くが表の全部にロックをかけ、そのあいだ誰も表を使えません。しかも、その文がロックを待っているだけで、後ろの人まで止まります。

![営業中のカフェ。左では、いつもどおり客に飲み物を出している。右では、古い棚の横に新しい棚を組み立て、店員がカップを少しずつ運ぶ。奥の古い棚には布がかけてある](img/migrate.webp)
<p class="fig-caption">止めずに、少しずつ入れかえる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| ALTER TABLE | 表の形（列・型・制約）を変える文 |
| ロック | 同じものを、ほかの人と同時に変えないための鍵 |
| デプロイ | 新しい版のアプリを出すこと。数分のあいだ、古い版と新しい版が同時に動く |
| NOT NULL と既定値 | 空を許さない印と、書かなかったときの値 |
| 大きな表 | 1 億行の表を 1 文で書きかえると、何十分もかかることがある |

### 表を変える文のロック

`alter table` は、特に書かれていなければ、いちばん強い ACCESS EXCLUSIVE ロックを取ります。そのあいだは、読むことも書くこともできません。問題は時間です。列を足す・名前を変える・既定値を変えるのは、表の定義を書きかえるだけなので一瞬です。表の全部を書き直す文（型の変更・乱数の既定値）や、全部を読んで確かめる文（`set not null`・制約の追加）は、行の数に比例して長くなります。

![表を変える11の文について、取るロック、読む人と書く人が止まるか、表を書き直すか、かかった時間を並べた表。型の変更や乱数の既定値は書き直しになる](img/migrate-locks.svg)
<p class="fig-caption">128万行の表で測った値。本番の表が100倍なら、赤い行の時間も約100倍になる。</p>

重い確かめは、弱いロックに分けられます。制約は `not valid` で足して（一瞬）、あとで `validate constraint`（書きこみを止めない）で確かめます。`check (列 is not null)` を確かめておけば、`set not null` は表を読まずに済みます。索引は `create index concurrently` で作ります（トランザクションの中では流せません）。

### ロックの列

ACCESS EXCLUSIVE を待っている文は、自分が待っているだけでなく、後ろに来たふつうの読みも止めてしまいます。長い集計が1つ動いているだけで、一瞬で終わるはずの `alter table` が、お店の全部の画面を止めます。だから、表を変える前に `set lock_timeout` で待つ時間の上限を決めます。あきらめたら、少しあとでやり直します。

![Aが読んでいる途中にBのALTERがロックを待つと、あとから来たCの読みもBの後ろで待たされる図。lock_timeoutを付けるとBが0.2秒であきらめ、Cはすぐ読める](img/migrate-queue.svg)
<p class="fig-caption">一瞬の ALTER でも、待つ時間が長ければお店は止まる。</p>

### 段階に分ける

アプリは1台ずつ入れかえる（ローリングデプロイ）ので、入れかえの途中は古い版と新しい版が同時に動きます。名前を変える・消すと、古い版の使う名前がなくなります。そこで、足す・移す・確かめる・切りかえる・消す、の段階に分けます（足して広げ、あとで縮めるので、expand / contract と呼ばれます）。

![列の名前を変える手順を6つの段階に分けた図。足す・移す・確かめる・読みの切りかえ・書きの切りかえ・消す。どの時点でも、動いている全部の版のアプリが正しく動く](img/migrate-steps.svg)
<p class="fig-caption">どの段階で止めても、お店は動き続ける。</p>

!!! question "考えてみよう　`A01-DB-006-Q1`"

    - 「`alter table orders rename column member_id to customer_id` は一瞬で終わるので安全」は正しいでしょうか。ロックとアプリの版の2つの面から考えてください。
    - ②で書き移しているあいだに、古い版のアプリが新しい注文を入れたら、customer_id はどうなりますか。手順の中で、それをどう防いでいますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>表のロックの強さ | ACCESS EXCLUSIVE は読みも書きも止める。SHARE は書きだけを止める。SHARE UPDATE EXCLUSIVE はどちらも止めない |
| <span class="term-star">★</span>段階的な変更（expand / contract） | 新しい形を足し、両方を使える期間をはさんでから、古い形を消す手順 |
| <span class="term-star">★</span>lock_timeout | ロックを待つ時間の上限。超えると文を取り消す（SQLSTATE `55P03`） |
| ☆表の書き直し | 表の全部の行を新しいファイルに書き直すこと。そのあいだ ACCESS EXCLUSIVE を持つ |
| ☆NOT VALID | 制約を、今ある行を確かめずに足す。あとで VALIDATE CONSTRAINT で確かめる |
| ☆書き移し（バックフィル） | 新しい列に、今ある行の値を入れること。小さく分けて、1回のトランザクションを短くする |

## 自分で作ろう　`A01-DB-006-H1`

**作るファイル：** `07-db/06-migrate/lint.py`（作業フォルダ`1-workspace`の中）

表を変える SQL を読んで、危ない書き方を知らせる検査の道具を作ります。判定の決まりは、`fixtures/ddl.json`（PostgreSQL 18 で測った結果）と合わせます。

<!-- design:07-db/06-migrate/lint.py -->
| 作るもの | すること |
|---|---|
| `Info` | kind・lock（ロックの名前か None）・rewrite・scan・column |
| `Context` | types（列 → 型）・not_null_checked（`check (列 is not null)` を確かめ済みの列の集合）・pending_checks（not valid で足した check の名前 → 列） |
| `type_rewrites(old, new)` | old が None なら True。varchar(n) と text から text、varchar(n) から varchar(m)（m ≥ n）は False。同じ型も False。ほかは True |
| `classify(sql, ctx=None)` | 大文字・空白・改行・最後の `;` を気にせず、文の種類と、ロック・書き直し・全部を読むかを返す。決まりは下の表。知らない文は ValueError |
| `lint(statements, types=None)` | 文を順に読み、`Finding(index, code, message)` のリストを返す。型と確かめた check を覚えながら進む |
<!-- /design -->

| 文 | kind | lock | rewrite・scan |
|---|---|---|---|
| `begin`・`commit`・`rollback`・`set …`・`reset …` | begin・commit・rollback・set | None | — |
| `alter table t add column c 型 …` | add_column | AccessExclusiveLock | 既定値に `random(`・`gen_random_uuid(`・`clock_timestamp(`・`timeofday(`・`nextval(` があるか、`generated always as (…) stored` なら書き直し |
| `alter column c type 新しい型` | alter_type | AccessExclusiveLock | `type_rewrites(元の型, 新しい型)` |
| `alter column c set not null` | set_not_null | AccessExclusiveLock | c が not_null_checked になければ scan |
| `alter column c set default …`・`drop default`・`drop not null` | set_default | AccessExclusiveLock | — |
| `add constraint n check (…)` | add_check | AccessExclusiveLock | `not valid` で終わらなければ scan |
| `add constraint n foreign key …` | add_fk | ShareRowExclusiveLock | `not valid` で終わらなければ scan |
| `validate constraint n` | validate | ShareUpdateExclusiveLock | scan |
| `rename column a to b`・`rename to …`・`drop column c` | rename_column・rename_table・drop_column | AccessExclusiveLock | — |
| `create [unique] index [concurrently] …` | create_index | concurrently なら ShareUpdateExclusiveLock、なければ ShareLock | scan |
| `update …` | update | RowExclusiveLock | ` where ` がなければ scan |

| code | 出すとき |
|---|---|
| `rewrite` | 書き直す文 |
| `scan-blocks-writes` | scan で、lock が AccessExclusive・Exclusive・ShareRowExclusive・Share のどれか |
| `breaking` | rename_column・rename_table・drop_column |
| `no-lock-timeout` | AccessExclusiveLock を取る文の前に、0 でない `set lock_timeout` がない（`= 0` にしたら、また無いのと同じ） |
| `concurrently-in-transaction` | `begin` と `commit`・`rollback` のあいだの create index concurrently |
| `big-update` | scan の update |

1つの文に当てはまる code が複数あれば、全部を出します。check の `(列 is not null)` を `not valid` なしで足したら、その列を not_null_checked に入れます。`not valid` で足した名前を validate したときも同じです。add column・alter type では型を、rename column では型の持ち主の名前を、覚えなおします。

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DB-006-H1
```

## 自分で作ろう　`A01-DB-006-H2`

**作るファイル：** `07-db/06-migrate/backfill.py`

<!-- design:07-db/06-migrate/backfill.py -->
| 作るもの | すること |
|---|---|
| `ranges(lo, hi, size)` | lo 以上 hi 以下を、size ずつの `(始まり, 終わり)`（終わりは含まない）のリストに。size < 1 は ValueError |
| `next_size(size, sec, target, low=100, high=100_000)` | 倍率 = target / sec を 0.5〜2 に収め（sec が 0 以下なら 2）、`round(size × 倍率)` を low〜high に収める |
| `eta(done, total, elapsed)` | ここまでの速さで、残り `total − done` にかかる秒数。done ≤ 0 は ValueError |
| `run(execute, lo, hi, size, target=None, pause=0.0, sleep=time.sleep, clock=time.perf_counter, on_batch=None)` | `execute(始まり, 終わり)`（書いた行の数を返す）を順に呼ぶ。target があれば毎回 next_size で大きさを変える。最後以外は pause 秒休む。on_batch があれば `(始まり, 終わり, 行の数, 秒)` で呼ぶ |
| `Report` | batches・rows・seconds（休みも含む全体）・slowest（1回のいちばん長い秒）・sizes（毎回の大きさ） |
<!-- /design -->

```bash
python check.py A01-DB-006-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 07-db/pg.py start
python 07-db/06-migrate/tools/ddl_probe.py
python 07-db/06-migrate/tools/backfill_pg.py
python 07-db/06-migrate/tools/lint_file.py 07-db/06-migrate/review/yamada_migration.sql
```

| 試したこと | 結果（PostgreSQL 18.7・128万行） |
|---|---|
| 列を足す（既定値なし・`default 0`・`default now()`） | どれも 0.000 秒。書き直しなし |
| `default gen_random_uuid()` で足す・`member_id type bigint` | 0.898 秒・0.385 秒。どちらも ACCESS EXCLUSIVE のまま表を書き直す |
| `code varchar(20)` を `varchar(50)`・`text` に | 0.000 秒。書き直しなし |
| `set not null`：そのまま／先に `check (total is not null)` を確かめておく | 0.029 秒（表を読む）／0.000 秒 |
| `validate constraint`・`create index concurrently` | 0.030 秒・0.273 秒。どちらも SHARE UPDATE EXCLUSIVE（書きこみを止めない） |
| A が読んでいる途中に B が列を足す。そのあと C が1行を読む | C は 1.53 秒待たされた（A が終わるまで） |
| 同じことを、B に `lock_timeout = '200ms'` を付けて | B は 0.21 秒で `55P03`。C はすぐに読めた |
| 72万行の書き移し：1つの update／2万件ずつ | 全体 1.6 秒／1.38 秒。同じ時間に注文を更新した人の最長の待ちは 1,368 ms／5 ms |
| 最初の5回から全体の時間を見積もる：id の範囲で／書き移す行の数で | 2.66 秒／1.54 秒（実際は 1.38 秒） |

![書き移しのあいだの、注文の更新のいちばん長い待ちを比べた横棒グラフ。1つのupdateでは1,368ミリ秒、2万件ずつでは5ミリ秒](img/migrate-backfill.svg)
<p class="fig-caption">全体の時間はほぼ同じでも、お店が待つ時間はまったく違う。</p>

!!! question "考えてみよう　`A01-DB-006-Q2`"

    - id の範囲で見積もると、実際の約2倍になりました。注文の id は 1〜120万と、200万1〜208万に分かれています。なぜ外れたのでしょうか。どう見積もれば外れにくいですか。
    - 本番の orders が5億行（今の約400倍）なら、`member_id type bigint` は何分くらい表を止めると見積もれますか。この見積もりが外れそうな理由も挙げてください。

!!! info "現場では"

    表を変える SQL は、アプリのコードと同じようにレビューし、CI で検査します（strong_migrations や squawk のような、危ない書き方を知らせる道具があります）。流すときは、lock_timeout を短くして何度かやり直し、長いトランザクションがないことを先に確かめます。
    大きな書き移しは、1回を短くして間に休みを入れ、レプリカの遅れやディスクの書きこみを見ながら進めます。

## AIの仕事を確かめよう

```text
PostgreSQL の orders 表の member_id 列を customer_id という名前にし、bigint に変えるマイグレーションを書いてください。サービスは止められません。
```

| 確かめること | どう確かめるか |
|---|---|
| 1回のデプロイで名前を変えていないか | あなたの lint.py に通し、`breaking` が出るか |
| 型の変更で書き直しにならないか | ddl_probe.py の決まりで、新しい列を足して移す手順になっているか |
| lock_timeout と、失敗したときのやり直しがあるか | ロックの列の実験と同じ状況（読んでいる接続を開いておく）で流してみる |

## レビューしよう　`A01-DB-006-R1`

山田さんのマイグレーション：`07-db/06-migrate/review/yamada_migration.sql`

- 12時のデプロイでこれを流すと、何が起きるかを、文ごとに説明してください。lint.py と、orders を写した表で流した結果を根拠にしてください。
- 同じ目的を、お店を止めずに達成する手順（SQL とアプリの版の順番）を書いてください。

## Claudeと答え合わせしよう

```text
A01-DB-006-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 表を変える文の重さは、ロックの強さ × 持っている時間。書き直しと全部を読む文は、行の数だけ長くなる
    - 一瞬の文でも、ロックを待つあいだ後ろの全員を止める。lock_timeout とやり直しを付ける
    - 名前や型を変えるときは、足す・移す・確かめる・切りかえる・消す、の段階に分ける
    - 大きな書き移しは、小さく分けて1回を短くする。見積もりは、書き移す行の数で

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| lint.py が `ALTER TABLE` を読めない | 最初に小文字にして、空白と改行を1つの空白にまとめたか |
| varchar(50) から varchar(20) が書き直しなしになる | 長くするときだけ書き直しなし。短くすると、今の値が入るかを確かめる必要がある |
| `set lock_timeout = 0` のあとも `no-lock-timeout` が出ない | 0 は「上限なし」。無いのと同じに戻す |
| run の seconds がテストと合わない | 休んだ時間も含めた、最初から最後までの時間か |
| backfill_pg.py で、書き移したあとも残りが 0 にならない | `customer_id is distinct from member_id` で、まだの行だけを選んでいるか（NULL どうしは同じとみなす） |

!!! next "次のレベル"

    次の `A01-DB-007` では、まちがって消したデータを、消す10分前の状態に戻す練習をします。
