---
id: A01-DB-001
title: 実行計画を読む（売上の画面が遅い）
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
  - title: "PostgreSQL 18 文書：Using EXPLAIN"
    url: "https://www.postgresql.org/docs/18/using-explain.html"
  - title: "PostgreSQL 18 文書：Multicolumn Indexes"
    url: "https://www.postgresql.org/docs/18/indexes-multicolumn.html"
  - title: "PostgreSQL 18 文書：CREATE INDEX"
    url: "https://www.postgresql.org/docs/18/sql-createindex.html"
  - title: "PostgreSQL 18 文書：Routine Vacuuming（Updating Planner Statistics）"
    url: "https://www.postgresql.org/docs/18/routine-vacuuming.html"
  - title: "PostgreSQL 18 文書：Resource Consumption（work_mem）"
    url: "https://www.postgresql.org/docs/18/runtime-config-resource.html"
  - title: "PostgreSQL 18 文書：Query Planning（random_page_cost）"
    url: "https://www.postgresql.org/docs/18/runtime-config-query.html"
---

# 実行計画を読む（売上の画面が遅い）

## このページでできるようになること

- `EXPLAIN (ANALYZE, BUFFERS)` の結果を木として読み、どの節に時間がかかっているか（自分の時間）を計算できる
- 見積もりの行の数と実際の行の数のずれから、統計が古い・列を関数で包んでいる、などの原因を見つけられる
- 索引を「付ければ速くなる」ではなく、列の順・書きこみの重さ・作るあいだのロックまで含めて決められる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/pg.py` | 最初からある。PostgreSQL のコンテナを動かす |
| `07-db/01-explain/tools/make_sales.sql` | 最初からある。こもれびの売上（作りもの、注文120万件・明細240万件）を作る |
| `07-db/01-explain/tools/scenarios.py` | 最初からある。問い合わせに手を入れながら測り、計画を `out/plans/` に保存する |
| `07-db/01-explain/plans/` | 最初からある。教室のパソコンで記録した計画（チェックはこれを使う） |
| `07-db/01-explain/review/yamada_indexes.sql` | 最初からある（`A01-DB-001-R1`で調べる） |
| `07-db/01-explain/plan.py` | 自分で作る（`A01-DB-001-H1`） |
| `07-db/01-explain/diagnose.py` | 自分で作る（`A01-DB-001-H2`） |

## 案件の場面

!!! case "相談　年末の売上の画面が、日に日に遅くなる"

    **店長より：**
    店ごとの1週間の売上を見る画面が、開くたびに待たされます。新しいレジを入れた日から、キャンペーンの集計は、ほとんど返ってこなくなりました。

    **北村CTOより：**
    山田さんが「索引を全部の列に付ける」案を出してくれました。付ける前に、実行計画を読んで、どこで時間を使っているかを確かめましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    倉庫から品物を集める段取りです。

    - 段取り表（実行計画）は、係の人（プランナー）が「何個ありそうか」の見積もりで作る
    - 見積もりのもとは、ときどき数える在庫の控え（統計）。控えが古いと、段取りを間違える
    - 棚を全部歩いて探す（Seq Scan）か、カードの引き出し（索引）から棚へ直行するか
    - 段取り表に、かかった時間と実際の個数を書きこんでもらう（`EXPLAIN ANALYZE`）

    **例えが合わないところ：** 倉庫の係は、途中で「思ったより多い」と気づけば段取りを変えます。PostgreSQL は、一度決めた計画を、実行の途中では変えません。

![左の人は、棚の箱を1つずつ明かりで調べる。右の人は1つの箱だけを持って歩く。手前の机では、係の人が木の形の段取りの図を見ている。横には時計がある](img/explain.webp)
<p class="fig-caption">全部の棚を歩くか、引き出しから直行するか。段取りは見積もりで決まる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| SELECT | 表から、条件に合う行を取り出す |
| 索引（インデックス） | 本のさくいんのように、行の場所をすばやく引く仕組み |
| JOIN | 2 つの表を、共通の列でつなぐ |
| 表を全部読む | 索引がなければ、全部の行を順に読んで調べる |
| 件数と速さ | 100 万行を全部読むのと、10 行だけ読むのでは、何けたも違う |

### 実行計画は木

問い合わせは、節（ノード）の木として実行されます。下の節が行を作り、上の節に渡します。`EXPLAIN (ANALYZE)` は、実際に動かして、節ごとに見積もりと実際を並べます。

| 項目 | 意味 |
|---|---|
| `rows`（cost の側） | 見積もった行の数（1回あたり） |
| `actual time=開始..終わり` | その節が最後の行を出すまでの時間（ミリ秒、1回あたりの平均、子の時間を含む） |
| `rows`（actual の側）・`loops` | 実際の行の数（1回あたりの平均）と、その節を動かした回数。PostgreSQL 18 では小数で出る |
| `Rows Removed by Filter` | 読んだけれど、条件に合わず捨てた行の数 |
| `Buffers: shared hit / read` | 読んだページの数（メモリにあった・読みこんだ） |

**自分の時間**（その節だけにかかった時間）は、「1回あたりの時間 × 回数」から、子の分を引いて求めます。並列の節（`Gather` の下）は、ワーカーとリーダーが同時に動き、時間は1つのプロセスあたりの平均で出ます。この教材では、`Gather` の下は「回数を掛けてプロセスの数で割る」と見なします（記録した計画で、合計の時間とつじつまが合います）。

![統計が古いときの実行計画の木。各節に見積もりと実際の行の数、自分の時間の棒がある。いちばん下のSeq Scanは見積もり1行が実際は2万6千行。上のNested LoopとMaterializeが重い](img/explain-tree.svg)
<p class="fig-caption">原因は下、時間は上に出る。</p>

### 計画は見積もりで決まる

プランナーは、表の統計（値の分かれ方の見本）から行の数を見積もり、いちばん安そうな計画を選びます。統計は `ANALYZE` で取ります。表が十分に変われば、autovacuum が自動で取り直します。統計に載っていない値が急に増えると、見積もりが外れます。

![統計が古いときは1行と見積もって総当たりの計画を選び16秒かかり、ANALYZEのあとは正しい見積もりで索引を使う計画を選び30ミリ秒で終わる、という2つの流れを並べた図](img/explain-stats.svg)
<p class="fig-caption">見積もり → 計画の選択 → 実際。どこでずれたかを読む。</p>

!!! question "考えてみよう　`A01-DB-001-Q1`"

    - 見積もりのずれは、木の下から上へ広がります。ずれの「根っこ」を探すとき、なぜいちばん下から見るのでしょうか。
    - `where (ordered_at at time zone 'Asia/Tokyo')::date = '2026-12-24'` は、ordered_at に索引があっても使えませんでした。なぜでしょうか。どう書きかえればよいでしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>実行計画 | データベースが問い合わせをどんな手順（読む方法・つなぐ方法・並べ方）で実行するかを、節の木で表したもの |
| <span class="term-star">★</span>統計（プランナーの統計） | 列の値の分かれ方の見本。行の数の見積もりに使う。`ANALYZE` で取る |
| <span class="term-star">★</span>複合索引 | 2つ以上の列を順に並べた索引。等しいで比べる列を先に置くと、読む範囲が狭くなる |
| ☆Seq Scan・Index Scan・Bitmap Heap Scan | 表を全部読む・索引で1行ずつ引く・索引で場所を集めてからまとめて読む |
| ☆Nested Loop・Hash Join | 外側の1行ごとに内側を探すつなぎ方・片方を表（ハッシュ）にしてつなぐ方法 |
| ☆work_mem | 並べ替えやハッシュが1つの操作で使えるメモリの上限（既定 4MB）。超えるとディスクを使う |

## 自分で作ろう　`A01-DB-001-H1`

**作るファイル：** `07-db/01-explain/plan.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 07-db/pg.py psql
#   explain (analyze, buffers) select count(*) from orders where store_id = 7;
#   \q
touch 07-db/01-explain/plan.py
```

<!-- design:07-db/01-explain/plan.py -->
| 作るもの | すること |
|---|---|
| `load(path)` | `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` の結果のファイルを読み、いちばん外の辞書（`"Plan"` と `"Execution Time"` を持つ）を返す |
| `nodes(top)` | 節を、親が先の順に並べた辞書のリスト。`id`（0から）・`depth`・`parent`（いちばん上は None）・`type`（Node Type）・`relation`（Relation Name、なければ Index Name、どちらもなければ None）・`est_rows`（Plan Rows）・`rows`（Actual Rows）・`loops`・`total_ms`・`self_ms`・`raw`（もとの辞書） |
| 時間の求め方 | `total_ms` ＝ Actual Total Time × Actual Loops ÷ プロセスの数（いちばん近い上の `Gather`・`Gather Merge` の Workers Launched＋1、なければ 1）。`self_ms` ＝ total_ms − 子の total_ms の合計（0 より小さければ 0） |
| `misestimate(node)` | 見積もりと実際の行の数の、大きいほう ÷ 小さいほう（小さいほうが 1 より小さければ 1 で割る）。両方 0 なら 1.0 |
| `hottest(top, n=3)` | self_ms の大きい順に n 個（同じなら id の順） |
| `num(x)`・`render(top)` | `num`：端数がなければ `1,280,000`、あれば `125.67`。`render`：1節1行（行頭に、self_ms がいちばん大きい節だけ `★`、ほかは空白1つ、深さ×空白2つ、`種類 on 名前`、自分の時間、`行 見積もり→実際`、回数が2以上なら `×回数`）。最後の行に合計の時間 |
<!-- /design -->

```bash
python 07-db/01-explain/plan.py 07-db/01-explain/plans/campaign_stale.json
python check.py A01-DB-001-H1
```

## 自分で作ろう　`A01-DB-001-H2`

**作るファイル：** `07-db/01-explain/diagnose.py`（H1 の plan.py を使う）

<!-- design:07-db/01-explain/diagnose.py -->
| 作るもの | すること |
|---|---|
| `filter_columns(text)` | Filter の文字列から、かっこの直後に「列 演算子 値」の形で比べている列の名前（`o.status` の `o.` は除く）を、重なりなし・名前の順で。関数や型変換で包んだ列は含めない。None なら空のリスト |
| `Finding`（dataclass） | `code`・`node`（節の id）・`message` |
| `diagnose(top)` | 見つけたものを、節の id の順（同じ節なら下の順）に返す |
| `seq-scan` | Seq Scan で、捨てた行（Rows Removed by Filter × 回数）が 1万以上、かつ 読んだ行の 9割以上。メッセージに filter_columns の列 |
| `function-on-column` | seq-scan に当たった節の Filter に、`)::型 演算子` か `関数名(列` がある（AND・OR・NOT は関数ではない） |
| `misestimate` | misestimate が 10 以上、かつ 大きいほうの行の数 × 回数 が 1,000 以上。ただし、子孫に同じ条件の節があれば知らせない（根っこだけ） |
| `join-filter`・`sort-disk` | Nested Loop の Rows Removed by Join Filter が 100万以上／Sort Space Type が Disk（メッセージに Sort Space Used の kB） |
<!-- /design -->

```bash
python 07-db/01-explain/diagnose.py 07-db/01-explain/plans/campaign_stale.json
python check.py A01-DB-001-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 07-db/01-explain/tools/scenarios.py
python 07-db/01-explain/plan.py 07-db/01-explain/out/plans/store_week_before.json
python 07-db/01-explain/diagnose.py 07-db/01-explain/out/plans/day_func.json
```

| 試したこと | 結果（`plans/` に記録した値。PostgreSQL 18.7、注文 120万件） |
|---|---|
| 店の1週間の売上：索引なし → ordered_at に索引 → (store_id, ordered_at) に索引 | 27.13 ms → 12.83 ms → 0.91 ms。索引なしでは、読んだ行の 99.97% を捨てていた |
| 1日の売上：列を `::date` で包む／範囲で比べる（ordered_at に索引あり） | 107.43 ms（Seq Scan）／1.61 ms（Bitmap Heap Scan） |
| 新しいレジの注文 8万件、統計を取り直す前 → `ANALYZE` のあと | 16,215.67 ms → 30.29 ms。前は見積もり 1 行・実際 2万6千行（×3）。Nested Loop が 3億1,992万組を比べて捨てた |
| 全部の注文を並べ替え：work_mem 4MB／256MB | ディスク 27,640 kB（external merge）で 371.05 ms／メモリ（quicksort）で 378.58 ms。この大きさでは差がなかった |
| 20万件を書きこむ：主キーだけ／索引を足して2個／6個 | 0.21 秒／0.35 秒／0.79 秒 |

![7つの問い合わせの実行時間を対数の目盛りで並べた横棒グラフ。店の1週間は27ミリ秒から0.91ミリ秒へ、1日の売上は107ミリ秒から1.61ミリ秒へ、キャンペーンは16.2秒から30ミリ秒へ縮む](img/explain-times.svg)
<p class="fig-caption">同じ答えを返す問い合わせでも、計画しだいで時間は何百倍も変わる。</p>

!!! question "考えてみよう　`A01-DB-001-Q2`"

    - `ANALYZE` のあとの計画でも、diagnose.py は「見積もり 226 行に実際 20 行（11倍のずれ）」と知らせました。それでも 30 ms で終わっています。ずれがあれば必ず直すべきでしょうか。何を見て決めますか。
    - work_mem を 4MB から 256MB に上げても、並べ替えは速くなりませんでした。なぜだと考えられますか。それでも本番で work_mem を大きくしたくなったら、何に気をつけますか。

!!! info "現場では"

    遅い問い合わせは、`pg_stat_statements`（問い合わせごとの回数と時間を集める拡張）や、遅い問い合わせのログ（`log_min_duration_statement`）で見つけてから、`EXPLAIN (ANALYZE, BUFFERS)` で読みます。`ANALYZE` は本当に実行するので、更新や削除の計画を見るときはトランザクションの中で行い、最後に取り消します。
    索引は、本番では `CREATE INDEX CONCURRENTLY` で作り、書きこみを止めないようにします。作ったあとは、使われているか（`pg_stat_user_indexes`）を見て、使われない索引を消します。

## AIの仕事を確かめよう

```text
この問い合わせが遅いです。速くする方法を教えてください（問い合わせと EXPLAIN ANALYZE の結果を貼る）。
```

| 確かめること | どう確かめるか |
|---|---|
| 計画のどの節を根拠にしているか | 「索引を付けましょう」だけでなく、Rows Removed by Filter や見積もりのずれを指しているか。plan.py の自分の時間と突き合わせる |
| 提案した索引が本当に使われるか | 作ってから、同じ `EXPLAIN (ANALYZE)` で計画と時間が変わったかを測る |
| 書きこみと作るあいだのロックに触れているか | 索引の数と書きこみの時間（この実験では 6個で約4倍）、`CONCURRENTLY` |

## レビューしよう　`A01-DB-001-R1`

山田さんの索引の案：`07-db/01-explain/review/yamada_indexes.sql`

- 1行ずつ、付けてよいか・意味がないか・害があるかを判断してください。判断の根拠に、このレッスンの計画と測った結果を使ってください。必要なら、コンテナで作って確かめてください。
- 「営業中に本番で流す」ことの問題を挙げ、どう流すべきかを書いてください。

## Claudeと答え合わせしよう

```text
A01-DB-001-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 実行計画は木。下から読み、自分の時間（1回あたり × 回数 − 子の分）で重い節を見つける
    - 計画は見積もりで決まる。見積もりと実際の行の数のずれは、統計の古さや書き方の問題の手がかり
    - 列を関数や型変換で包むと、列の索引は使えない。範囲で比べるか、同じ式の索引を作る
    - 索引は読む速さと引きかえに、書きこみを重くし、作るあいだ書きこみを止める。測って、必要なものだけ付ける

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 自分の時間が合計より大きくなる | `Gather` の下で、回数を掛けたあとプロセスの数で割っているか |
| Bitmap Index Scan の名前が None になる | Relation Name がない節は Index Name を使う |
| Filter の列に `date` が入る | `::date =` の `date` は型の名前。`(` の直後の名前だけを列とみなす |
| ずれが何か所も出る | 子孫にずれがある節は、根っこではないので知らせない |
| scenarios.py が `docker` のエラーで止まる | Docker が動いているか。`python 07-db/pg.py start` で起動できるか |

!!! next "次のレベル"

    次の `A01-DB-002` では、索引の中身の B木を自分で作り、検索・挿入・分割で何が起きるかを確かめます。
