---
id: A01-DB-005
title: MVCCを作る（読む人が書く人を待たない）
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
  - title: "PostgreSQL 18 文書：Concurrency Control（Introduction）"
    url: "https://www.postgresql.org/docs/18/mvcc-intro.html"
  - title: "PostgreSQL 18 文書：System Columns（xmin・xmax・ctid）"
    url: "https://www.postgresql.org/docs/18/ddl-system-columns.html"
  - title: "PostgreSQL 18 文書：Snapshot Information Functions（pg_current_snapshot）"
    url: "https://www.postgresql.org/docs/18/functions-info.html"
  - title: "PostgreSQL 18 文書：Routine Vacuuming"
    url: "https://www.postgresql.org/docs/18/routine-vacuuming.html"
  - title: "PostgreSQL 18 文書：VACUUM"
    url: "https://www.postgresql.org/docs/18/sql-vacuum.html"
  - title: "PostgreSQL 18 文書：Heap-Only Tuples (HOT)"
    url: "https://www.postgresql.org/docs/18/storage-hot.html"
---

# MVCCを作る（読む人が書く人を待たない）

## このページでできるようになること

- PostgreSQL の行の版（xmin・xmax）とスナップショットを実際に見て、だれにどの版が見えるかを説明できる
- 版を持つデータとスナップショット、VACUUM を自分で作り、長いトランザクションが版を消せなくする理由を確かめられる
- 表が膨らむ・VACUUM FULL で止まる・HOT 更新にならない、といった運用の問題を、版の仕組みから説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/05-mvcc/tools/pg_mvcc.py` | 最初からある。PostgreSQL で、版・スナップショット・VACUUM・HOT 更新を確かめる |
| `07-db/05-mvcc/review/yamada_ops.md` | 最初からある（`A01-DB-005-R1`で調べる） |
| `07-db/05-mvcc/mvcc.py` | 自分で作る（`A01-DB-005-H1`） |
| `07-db/05-mvcc/vacuum.py` | 自分で作る（`A01-DB-005-H2`） |

## 案件の場面

!!! case "相談　夜の集計中でも、在庫の画面が止まらないのはなぜ？"

    **店長より：**
    夜に4時間かかる集計を流していても、昼間の在庫の更新は止まりません。でも最近、在庫の表がどんどん大きくなって、画面が遅くなってきました。

    **北村CTOより：**
    PostgreSQL は、更新しても古い行をすぐには消しません。読む人と書く人がお互いを待たないための仕組み（MVCC）です。仕組みを自分で作ってみると、なぜ表が膨らむのかも分かります。

## まずイメージをつかもう

!!! analogy "例えると"

    店の掲示板では、紙を書き直さずに、新しい紙を上から重ねて貼ります。

    - 読む人は、読み始めたときに掲示板を写真に撮り、その写真を見る（スナップショット）。あとから紙が貼られても、写真は変わらない
    - 貼る人は、読む人を待たずに新しい紙を貼れる
    - 誰の写真にも写っていない古い紙だけを、あとで片づける（VACUUM）

    **例えが合わないところ：** 本物の写真は掲示板の全部を写しますが、スナップショットは「どのトランザクションが終わっていたか」という番号の記録だけです。紙（版）は全部ページの中に残っていて、読むたびに、その番号で見えるかどうかを判断します。

![壁の掲示板に、紙が重ねて貼られている。左の人はカメラで掲示板を写す。右の店員は新しい紙を貼り、もう1人は落ちた古い紙をほうきで集める](img/mvcc.webp)
<p class="fig-caption">書き直さずに重ね、誰にも見えなくなった紙だけを片づける。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| トランザクション | いくつかの変更を、全部するか全部しないかのまとまりにする |
| コミット | トランザクションの変更を確定させる。確定するまで、ほかの人には見えない |
| 同時に読む・書く | 読む人と書く人は同時にいる。どちらにも正しい答えを返したい |
| 削除 | DELETE しても、すぐには場所が空かないことがある |
| ID の順 | 先に始めたトランザクションほど、小さな番号を持つ |

### 行の版

PostgreSQL のどの行にも、見えない列 `xmin`（その版を作ったトランザクションの番号）と `xmax`（その版を消したトランザクションの番号。消されていなければ 0）があります。`update` は行を上書きせず、古い版の xmax に自分の番号を入れて、新しい版を足します。`delete` は xmax を入れるだけです。

![PostgreSQLのページの中に、本店1000（xmaxに更新した番号）、本店1200、駅前店500の3つの版が並ぶ図。右に、スナップショットごとに見える版を書いた](img/mvcc-versions.svg)
<p class="fig-caption">pageinspect で見た、実際のページの中身。</p>

### スナップショット

スナップショットは `xmin:xmax:動いている番号` の3つです。xmin はいちばん古い動いている番号、xmax は終わったうちでいちばん大きい番号＋1です。xmax 以上の番号と、動いている番号の結果は、見えません。READ COMMITTED は文ごとに、REPEATABLE READ は最初の文でスナップショットを取ります。

![トランザクションの番号を左から並べて色分けした図。xminより前と、そのすぐ後の1つは終わった番号。xminは動いている番号。xmaxから右は見えない](img/mvcc-snapshot.svg)
<p class="fig-caption">番号だけで、どの版が見えるかを決められる。</p>

### VACUUM

古い版は、まだ誰かのスナップショットから見えるかもしれないので、すぐには消せません。VACUUM は、もう誰にも見えない版の場所を、同じ表の中で使い回せるようにします（ふつうはファイルを小さくしません）。自動の VACUUM（autovacuum）は、既定で動いています。`VACUUM FULL` は表を新しいファイルに詰め直しますが、そのあいだ表を全部ロックします（ACCESS EXCLUSIVE）。

!!! question "考えてみよう　`A01-DB-005-Q1`"

    - REPEATABLE READ のトランザクション A が行を読んだあと、B がその行を更新して確定しました。A も同じ行を更新しようとすると、PostgreSQL はエラー（40001）を返します。なぜ、B の新しい値に対して A の更新をしてはいけないのでしょうか。READ COMMITTED なら、どうなりますか。
    - 4時間かかる REPEATABLE READ の集計が動いているあいだ、ほかの表で何百万回も更新があっても、VACUUM は古い版を消せません。なぜですか。集計の表と関係のない表でも、消せないのはなぜですか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>MVCC | 行の版をいくつも持ち、トランザクションごとに見える版を変える仕組み。読む人と書く人がお互いを待たない |
| <span class="term-star">★</span>スナップショット | ある時点で、どのトランザクションが終わっていたかの記録。見える版を決める |
| <span class="term-star">★</span>VACUUM | もう誰にも見えない版の場所を、使い回せるようにする処理 |
| ☆xmin・xmax | 版を作った・消したトランザクションの番号。PostgreSQL の見えない列 |
| ☆HOT 更新 | 索引の列を変えず、同じページに空きがあるときの更新。索引に新しい項目を足さない |
| ☆fillfactor | 表のページを、最初にどこまで詰めるかの割合。表の既定は 100 |

## 自分で作ろう　`A01-DB-005-H1`

**作るファイル：** `07-db/05-mvcc/mvcc.py`（作業フォルダ`1-workspace`の中）

<!-- design:07-db/05-mvcc/mvcc.py -->
| 作るもの | すること |
|---|---|
| `Version` | key・value・xmin・xmax（既定 0）を持つ |
| `Snapshot` | xmin・xmax・xip（動いている番号の集合）を持つ |
| `Store()` | `versions`（版のリスト）・`status`（番号 → `"active"`・`"committed"`・`"aborted"`）・`active`（番号 → Tx）・`next_xid`（1 から） |
| `Store.begin(level="read committed")` | 番号を1つ進めて Tx を返す。level は `"read committed"` か `"repeatable read"`（ほかは ValueError） |
| `Store.take_snapshot()` | xmax = 終わった（確定か取り消し）いちばん大きい番号＋1（なければ 1）。xip = 動いていて xmax より小さい番号。xmin = xip の最小（空なら xmax） |
| `Store.is_visible(v, snap, me)` | 作ったのが自分か、snap から見て確定しているなら作られている。xmax が 0・または自分以外で snap から見て確定していないなら、消されていない。xmax が自分なら見えない |
| Tx の `read(key)`・`scan()` | 見える版の値（なければ None）・`{key: 値}`（key の順）。read committed は操作のたびに、repeatable read は最初の操作でスナップショットを取る |
| Tx の `write(key, value)`・`delete(key)` | いま有効な版（取り消されておらず、確定した人に消されていない、いちばん新しい版）の xmax に自分の番号を入れ、write なら新しい版を足す。下の決まりで例外を投げる |
| `Busy`・`SerializationFailure` | 有効な版を、動いているほかの人が消した・作ったなら Busy。repeatable read で、有効な版がスナップショットから見えない（あとで確定した人が作った）なら、または見えている行が確定した人に消されていたなら SerializationFailure |
| Tx の `commit()`・`abort()` | status を変え、active から外す |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DB-005-H1
```

## 自分で作ろう　`A01-DB-005-H2`

**作るファイル：** `07-db/05-mvcc/vacuum.py`（H1 の mvcc.py を使う）

<!-- design:07-db/05-mvcc/vacuum.py -->
| 作るもの | すること |
|---|---|
| `horizon(store)` | 動いているトランザクションの番号と、そのスナップショットの xmin、それに `next_xid` のうち、いちばん小さいもの |
| `stats(store)` | いま取ったスナップショットで見える版の数（live）と、見えない版の数（dead）。`{"versions", "live", "dead"}` |
| `vacuum(store)` | 取り消した人が作った版と、確定した人が消し、その番号が horizon より小さい版を `store.versions` から取り除く。`{"removed": 消した数, "kept_dead": 残った dead, "live": live}` |
<!-- /design -->

```bash
python check.py A01-DB-005-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 07-db/pg.py start
python 07-db/05-mvcc/tools/pg_mvcc.py
```

| 試したこと | 結果（PostgreSQL 18.7） |
|---|---|
| A（REPEATABLE READ）が読んだあと、B が 1000 → 1200 に更新して確定 | A は 1000 のまま。新しい接続は 1200。ページには2つの版が並ぶ |
| そのあと A も同じ行を更新／READ COMMITTED で同じことをする | `40001 could not serialize access due to concurrent update`／エラーなしで、1200 から引いた 1100 |
| 20万行を全部更新し、A（読んだまま）が開いているあいだに VACUUM | dead 200,000 のまま消せない。A は古い値を読み続ける |
| A を確定してから VACUUM、さらにもう一度全部更新 | dead 0。大きさは 13.8 MB のまま。次の更新は空いた場所を使い、13.8 MB のまま |
| 20万行の全部の更新を5回：VACUUM なし／毎回 VACUUM | 17.8 → 106.5 MB／35.5 MB で止まる |
| VACUUM FULL（106.5 MB の表） | 0.06 秒で 17.8 MB。読んでいるトランザクションがあると、その終わりを待つ |
| 索引のない列の更新：fillfactor 100／50 | HOT 0 件で、索引が 2,208 → 4,408 KB／HOT 100,000 件で、索引も表も大きさが変わらない |
| fillfactor 50 で、索引のある列を更新 | HOT 0 件。索引が 2,208 → 4,408 KB |

![20万行の表を全部更新する回数と、表の大きさの折れ線グラフ。VACUUMしないと106.5MBまで増え、毎回VACUUMすると35.5MBで止まる。FULLで17.8MBに戻る](img/mvcc-growth.svg)
<p class="fig-caption">VACUUM は場所を使い回せるようにするだけで、ファイルは小さくしない。</p>

あなたの mvcc.py と vacuum.py でも、同じことが起きるかを確かめてみてください。1000 行を10回更新し、毎回 vacuum すると、版の数は 1000 のままです。最初に REPEATABLE READ で読んだまま閉じないトランザクションがあると、2000、3000…と増え、10回で 11,000 になりました（模範解答で測った値）。

!!! question "考えてみよう　`A01-DB-005-Q2`"

    - fillfactor を 50 にすると、HOT 更新が全部の行で起き、索引が大きくなりませんでした。代わりに失うものは何ですか。どんな表なら fillfactor を下げる価値がありますか。
    - VACUUM のあとでも、表の大きさ（13.8 MB）は小さくなりませんでした。これは問題ですか。どんなときに VACUUM FULL を考え、そのときに何に気をつけますか。

!!! info "現場では"

    `pg_stat_user_tables` の `n_dead_tup` と `last_autovacuum`、`pg_stat_activity` の `backend_xmin` と `xact_start` を見張ります。いちばん古いスナップショットが長く残っていると、どの表の VACUUM も進みません。`idle_in_transaction_session_timeout` で、開いたまま放置された接続を切る設定もあります。
    詰め直しが必要なときは、表を全部ロックする時間が短い詰め直しの拡張（pg_repack など）を検討することがあります。

## AIの仕事を確かめよう

```text
PostgreSQL の表が大きくなってきました。小さくする方法を教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| まず原因（VACUUM が止まっている・古いスナップショット）を調べるよう言っているか | `n_dead_tup`・`last_autovacuum`・`backend_xmin` を見る手順があるか |
| VACUUM FULL のロックに触れているか | 読むトランザクションを開いたまま VACUUM FULL を流し、待つかを pgsession.py で確かめる |
| 「VACUUM で小さくなる」と言っていないか | VACUUM の前後で `pg_relation_size` を測る |

## レビューしよう　`A01-DB-005-R1`

山田さんの運用メモ：`07-db/05-mvcc/review/yamada_ops.md`

- 表が膨らんだ原因を、メモの中の様子（数字）と、したことから説明してください。
- 6つの「したこと・考えたこと」のそれぞれについて、正しいか・何が問題か・代わりにどうするかを書いてください。

## Claudeと答え合わせしよう

```text
A01-DB-005-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 更新は上書きせず、新しい版を足す。見える版は、スナップショットの番号で決まる
    - 古い版は、いちばん古いスナップショットより前に消されたものしか片づけられない。長いトランザクションは、全部の表の VACUUM を止める
    - VACUUM は場所を使い回せるようにする。VACUUM FULL は詰め直すが、表を全部ロックする
    - 読む人と書く人は待たないが、同じ行を書く人どうしは待つ（前のレッスン）

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| repeatable read なのに、あとで確定した値が見える | スナップショットを最初の操作で1回だけ取り、そのあと使い回しているか |
| 自分が書いた値が見えない | is_visible で、xmin が自分なら作られている、と扱ったか |
| 取り消したあと、その行を更新できない | いま有効な版を探すとき、取り消した人が作った版を飛ばしているか。取り消した人の xmax は、消されていない扱い |
| vacuum が何も消さない | 閉じていないトランザクション（テストで begin したまま）が残っていないか |
| pg_mvcc.py で xmin の番号が本文と違う | 番号は、データベースでそれまでに動いたトランザクションの数で変わる。並び方を見る |

!!! next "次のレベル"

    次の `A01-DB-006` では、お店を止めずに表の形を変える手順を、ロックと時間を測りながら組み立てます。
