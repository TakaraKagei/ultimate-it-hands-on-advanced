---
id: A01-DB-007
title: PITRとレプリカ（誤って消した10分前に戻す）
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
  - title: "PostgreSQL 18 文書：Continuous Archiving and Point-in-Time Recovery (PITR)"
    url: "https://www.postgresql.org/docs/18/continuous-archiving.html"
  - title: "PostgreSQL 18 文書：Write Ahead Log（archive_timeout・recovery target）"
    url: "https://www.postgresql.org/docs/18/runtime-config-wal.html"
  - title: "PostgreSQL 18 文書：Log-Shipping Standby Servers（ストリーミングレプリケーション）"
    url: "https://www.postgresql.org/docs/18/warm-standby.html"
  - title: "PostgreSQL 18 文書：The Cumulative Statistics System（pg_stat_replication）"
    url: "https://www.postgresql.org/docs/18/monitoring-stats.html"
  - title: "PostgreSQL 18 文書：Replication（recovery_min_apply_delay）"
    url: "https://www.postgresql.org/docs/18/runtime-config-replication.html"
---

# PITRとレプリカ（誤って消した10分前に戻す）

## このページでできるようになること

- WAL の保管とベースバックアップで、ある時点（ある トランザクションの直前）に戻す手順を、実際のコンテナで行える
- pg_waldump の出力から事故のトランザクションを見つけ、戻す目標を決められる
- レプリカの遅れを LSN の差で測り、レプリカとバックアップの役割の違いを説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/07-pitr/tools/lab.py` | 最初からある。主・復元用・レプリカのコンテナを作る実験室（名前は uitho-pitr- で始まる） |
| `07-db/07-pitr/tools/accident.py` | 最初からある。事故を起こし、3つの目標で復元して比べる |
| `07-db/07-pitr/tools/replica.py` | 最初からある。レプリカを作り、遅れを測る |
| `07-db/07-pitr/fixtures/` | 最初からある。実験室で取った WAL と遅れの記録（チェックが使う） |
| `07-db/07-pitr/review/yamada_backup.md` | 最初からある（`A01-DB-007-R1`で調べる） |
| `07-db/07-pitr/waldump.py` | 自分で作る（`A01-DB-007-H1`） |
| `07-db/07-pitr/lag.py` | 自分で作る（`A01-DB-007-H2`） |

## 案件の場面

!!! case "相談　注文を全部消してしまった"

    **店長より：**
    古い注文を消そうとして、`where` を付け忘れました。`delete from orders` で全部消えました。消してから気づくまでのあいだにも、新しい注文が入っています。

    **北村CTOより：**
    レプリカにも、もう消したことが伝わっています。WAL を保管していれば、消す直前まで戻せます。手順を練習しておきましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    店の帳簿には、その日の出来事を1行ずつ書き足していきます。

    - 月に一度、帳簿の全部を写しておく（ベースバックアップ）
    - 毎日の書き足しも、別の箱に保管しておく（WAL の保管）
    - インクをこぼしたら、写しから始めて、こぼす直前の行まで書き写し直す（PITR）
    - 窓の向こうで同じ帳簿を写している人（レプリカ）は、こぼしたしみまで写してしまう

    **例えが合わないところ：** 帳簿の行は人が読める文ですが、WAL はページのどこをどう変えたかの記録です。読むには pg_waldump のような道具が要り、戻すときはデータベースが自分で流し直します。

![店員が大きな帳簿を広げ、インクのしみのあるページの手前にしおりを挟んでいる。奥の窓の向こうでも同じ帳簿を写していて、そこにも同じしみがある](img/pitr.webp)
<p class="fig-caption">写しは、しみまで写す。戻すには、しみの直前で止める。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| バックアップ | ある時点のデータの写し。それより後の変更は入っていない |
| WAL | 変更を先に書く記録。落ちても、これを読み直して戻せる |
| レプリカ | 本番の DB の変更を、ほかのサーバーが追いかけて持つ写し |
| 時刻と順番 | トランザクションには、順に増える番号が付く |
| 誤った操作 | DELETE や DROP は、レプリカへもすぐ届く |

### WAL の保管と、ある時点への復元（PITR）

PostgreSQL は、データを変える前に、その変更を WAL（先に書くログ）に書きます。`archive_mode = on` と `archive_command` で、使い終わった WAL を1本ずつ別の場所に保管できます。ベースバックアップ（`pg_basebackup` で取る全体のコピー）と、そこから途切れずにつながる WAL があれば、ベースバックアップより後のどの時点にでも戻せます。

![主がWALを1本ずつ保管し、ベースバックアップのコピーに、保管したWALを目標の時点まで流して止める仕組みの図](img/pitr-wal.svg)
<p class="fig-caption">戻すのは別のコンテナ。主は動かしたまま、必要な行だけを取り出せる。</p>

戻す目標は、時刻（`recovery_target_time`）・トランザクション番号（`recovery_target_xid`）・WAL の位置（`recovery_target_lsn`）で決めます。`recovery_target_inclusive = false` にすると、目標の直前で止まります。目標に着いたあとの動きは `recovery_target_action` で決め、既定は一時停止（pause）です。

### レプリカ

レプリカは、主から WAL を受け取り続けて、同じ変更を流し続けるデータベースです。読むだけの問い合わせを受けられます。主が壊れたら、代わりになれます。ただし、まちがえた変更もすぐに流します。既定は非同期なので、主が確定してからレプリカに届くまでの、わずかな遅れがあります。

### 遅れの測り方

`pg_stat_replication` の `replay_lag` は、レプリカから返事が来たときに計られる時間です。より確かなのは、WAL の位置（LSN）の差です。主の今の位置（`pg_current_wal_lsn()`）から、レプリカが反映した位置（`replay_lsn`）を引けば、何バイト遅れているかが分かります。

!!! question "考えてみよう　`A01-DB-007-Q1`"

    - 店長は「10時5分ごろに消した」と覚えていました。`recovery_target_time = '10:04'` で戻すと、何が困りますか。どうすれば、消す直前まで正確に戻せますか。
    - 消す直前まで戻したデータベースで、主を置きかえると、事故のあとに入った注文はどうなりますか。代わりにどうしますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>PITR | ベースバックアップに、保管した WAL を目標まで流して、ある時点の状態に戻すこと |
| <span class="term-star">★</span>ベースバックアップ | ある時点のデータベースの全体のコピー。PITR の出発点 |
| <span class="term-star">★</span>レプリカ | 主から WAL を受け取って、同じ変更を流し続けるデータベース。バックアップの代わりにはならない |
| ☆LSN | WAL の中の位置。`0/7E022DC0` のように書く。差を取るとバイト数になる |
| ☆RPO・RTO | 失ってもよいデータの時間（RPO）と、戻すまでにかかってよい時間（RTO）の目標 |
| ☆archive_timeout | 書きこみが少なくても、この秒数ごとに WAL を区切って保管させる設定 |

## 自分で作ろう　`A01-DB-007-H1`

**作るファイル：** `07-db/07-pitr/waldump.py`（作業フォルダ`1-workspace`の中）

`fixtures/waldump.txt` は、実験室で事故を起こしたときの WAL を pg_waldump で読んだものです（Heap と Transaction の行だけ）。

<!-- design:07-db/07-pitr/waldump.py -->
| 作るもの | すること |
|---|---|
| `lsn(text)`・`fmt_lsn(n)` | `"0/7022DC0"` ⇄ 数。上の 32 ビットが `/` の左（16進） |
| `Record` | rmgr・xid・lsn（数）・kind（desc の最初の語）・time（COMMIT・ABORT の時刻の文字列。ほかは None） |
| `parse(lines)` | `rmgr: 名前 len (rec/tot): …, tx: 番号, lsn: 位置, prev 位置, desc: 種類 …` の形の行だけを Record にする |
| `Tx` | xid・inserts・updates・deletes・first_lsn・end_lsn・status（`"committed"`・`"aborted"`・None）・time |
| `transactions(records)` | xid ごとにまとめた辞書（xid 0 は入れない）。Heap の INSERT・INSERT+INIT は inserts、UPDATE・HOT_UPDATE は updates、DELETE は deletes。Transaction の COMMIT・ABORT で status・end_lsn・time。first_lsn はいちばん小さい位置 |
| `suspects(txs, min_rows=100)` | 確定したトランザクションのうち、deletes + updates が min_rows 以上のもの（first_lsn の順） |
| `recovery_settings(tx)` | `{"recovery_target_xid": "番号", "recovery_target_inclusive": "false"}` |
| `committed_after(txs, tx)` | tx より後に確定した（end_lsn が大きい）トランザクション（end_lsn の順） |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DB-007-H1
```

## 自分で作ろう　`A01-DB-007-H2`

**作るファイル：** `07-db/07-pitr/lag.py`

`fixtures/lag_samples.json` は、0.1 秒ごとに主で取った遅れの記録です。1つの記録は `{"t": 時刻, "current": 主の位置, "sent", "replay": 反映した位置, "replay_lag": 秒}` の形です。

<!-- design:07-db/07-pitr/lag.py -->
| 作るもの | すること |
|---|---|
| `lsn(text)`・`lag_bytes(sample)` | 主の位置 − 反映した位置（バイト）。replay がなければ None |
| `stalls(samples, min_sec=1.0)` | 遅れ（lag_bytes > 0）があるのに、replay が次の記録でも変わらない期間。`{"start", "end", "sec", "max_bytes", "reported_lag_mid"}` のリスト。start は止まった最初の記録の t、end は replay が変わった記録の t（最後まで変わらなければ最後の記録の t）。reported_lag_mid は期間のまん中（`len // 2` 番め）の記録の replay_lag（None なら 0）。記録が1つだけの期間と、sec が min_sec 未満の期間は入れない |
| `replay_rate(samples)` | となり合う記録で、replay が進んだバイト ÷ 秒の最大 |
| `recovery_time(base_gb, copy_mb_s, wal_mb_per_h, hours_since_base, replay_mb_s)` | `{"copy_sec": 戻す秒, "replay_sec": WAL を流す秒, "total_sec": 合計}`（それぞれ小数1けたに丸める） |
| `worst_loss_sec(archive_timeout_s, replica=False, replica_lag_s=0.0)` | レプリカがなければ archive_timeout（秒）、あればレプリカの遅れ |
<!-- /design -->

```bash
python check.py A01-DB-007-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 07-db/07-pitr/tools/lab.py up
python 07-db/07-pitr/tools/accident.py
python 07-db/07-pitr/tools/replica.py
python 07-db/07-pitr/tools/lab.py down          # 終わったら、実験室を全部消す
```

| 試したこと | 結果（PostgreSQL 18.7・実験室） |
|---|---|
| ベースバックアップのあと、注文を入れ続け、`delete from orders` で全部消す | 消す直前 1,300 件。消したあとも 200 件の注文が入った |
| 時刻（店長が覚えていた時刻）で戻す | 1,200 件。覚えていた時刻から消すまでの 100 件を失う |
| トランザクション番号（pg_waldump で見つけた）の直前で戻す | 1,300 件。消す直前まで全部ある。復元にかかったのは 0.64 秒 |
| 最後まで流す | 200 件。事故まで再現する |
| 番号で戻したコンテナから、消えた注文だけを主に戻す | 1,500 件（事故のあとの注文も残る） |
| 主で確定した行が、レプリカで見えるまで | 中央 0.3 ミリ秒。delete も 0.2 ミリ秒でレプリカに届いた |
| レプリカに書く | `cannot execute INSERT in a read-only transaction` |
| 100万行を入れるあいだの遅れ | 最大 約 90 MB の差。replay_lag は 0.2 秒ほど |
| レプリカを一時停止して、主に50万行 | 反映が 4.15 秒止まり、差は 175 MB。そのあいだの replay_lag は 0.05 秒のまま |

![レプリカの遅れの折れ線グラフ。重い書きこみで差が約90MBになり、レプリカを止めると175MBまで開く。そのあいだreplay_lagは0.05秒のままで、再開したあと急に約4秒になる](img/replica-lag.svg)
<p class="fig-caption">レプリカが返事をしないあいだ、replay_lag は古い値のまま。LSN の差は正直に増える。</p>

![ベースバックアップから事故、気づくまでの時間の流れの図。時刻・トランザクション番号・最後まで、の3つの目標で戻した結果の件数を並べた](img/pitr-timeline.svg)
<p class="fig-caption">どこで止めるかで、残る注文の数が変わる。</p>

!!! question "考えてみよう　`A01-DB-007-Q2`"

    - レプリカを止めているあいだ、replay_lag は 0.05 秒のままでした。replay_lag だけで知らせる見張りは、どんなときに役に立たないでしょうか。何を一緒に見張りますか。
    - 本番が 200 GB で、ベースバックアップを毎週日曜に取り、WAL が1時間に 2 GB 出るとします。土曜の夜に戻すとき、何がいちばん時間を食いますか。lag.py の recovery_time で見積もり、短くする方法を挙げてください（戻す速さ 200 MB/秒、WAL を流す速さ 50 MB/秒とする）。

!!! info "現場では"

    WAL の保管とベースバックアップの管理には、pgBackRest や Barman のような道具や、クラウドのマネージドなデータベースの「ある時点への復元」の機能を使うことが多いです。どれを使っても、決まった間隔で実際に戻してみて、戻るまでの時間を測ります。
    わざと遅らせて流すレプリカ（`recovery_min_apply_delay`）を置き、まちがえた変更が届く前に止める、という使い方もあります。

## AIの仕事を確かめよう

```text
PostgreSQL でまちがえて delete してしまいました。元に戻す方法を教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 主を止めて上書きする手順だけになっていないか | 事故のあとに入ったデータをどう扱うかが書かれているか |
| 戻す目標の決め方 | 時刻だけでなく、トランザクション番号や LSN を pg_waldump で見つける手順があるか |
| 「レプリカから戻せる」と言っていないか | 実験室で delete がレプリカに届くまでの時間を確かめる |

## レビューしよう　`A01-DB-007-R1`

山田さんの計画：`07-db/07-pitr/review/yamada_backup.md`

- いまの仕組みで、目標（失うデータ1分・復旧30分）は守れますか。項目ごとに、守れない理由と、代わりの仕組みを書いてください。
- 戻す練習を、どんな形で、どのくらいの間隔で行うかを提案してください。

## Claudeと答え合わせしよう

```text
A01-DB-007-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ベースバックアップと、途切れずにつながる WAL があれば、その後のどの時点にでも戻せる
    - 時刻ではなく、事故のトランザクションの直前（xid と inclusive = false）で止めると正確
    - 戻すのは別の場所に。必要な行だけを主に戻せば、事故のあとのデータも残る
    - レプリカは事故もすぐ写す。遅れは LSN の差で測り、レプリカの返事が止まっていないかも見る
    - 戻す練習をしていないバックアップは、戻せるか分からない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 復元したコンテナが起動しない | `docker logs uitho-pitr-restore` で、restore_command と目標の書き方を確かめる。WAL が途切れていないか |
| 戻したのに 0 件 | 目標が事故より後になっていないか。inclusive が true のままだと、事故のトランザクションまで流す |
| waldump.py で COMMIT の時刻が取れない | `desc: COMMIT` のあとの日時を、時刻のない ABORT にも対応して読んでいるか |
| stalls が2つに分かれる | replay が同じかどうかだけで期間をつなぐ。lag_bytes が途中で増えても、同じ期間 |
| 実験室のコンテナが残っている | `python 07-db/07-pitr/tools/lab.py down` で、uitho-pitr- のコンテナ・ボリューム・ネットワークを全部消す |

!!! next "次のレベル"

    次の `A01-DB-008` では、集計のたびに重い JOIN を減らすために、正規形をわざと崩す判断を、測りながら考えます。
