---
id: A01-DB-003
title: ウィンドウ関数とWITH（前日比と順位を出したい）
level: 上級
area: データベース
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  postgresql: "18.7"
  sqlite: "3.54"
  python: "3.14"
sources:
  - title: "PostgreSQL 18 文書：Window Functions（チュートリアル）"
    url: "https://www.postgresql.org/docs/18/tutorial-window.html"
  - title: "PostgreSQL 18 文書：Window Function Calls（枠の決まり）"
    url: "https://www.postgresql.org/docs/18/sql-expressions.html#SYNTAX-WINDOW-FUNCTIONS"
  - title: "PostgreSQL 18 文書：WITH Queries（Common Table Expressions）"
    url: "https://www.postgresql.org/docs/18/queries-with.html"
  - title: "SQLite：Window Functions"
    url: "https://www.sqlite.org/windowfunctions.html"
---

# ウィンドウ関数とWITH（前日比と順位を出したい）

## このページでできるようになること

- 前日比・移動平均・店ごとの上位・累計の割合・上司のたどり方を、ウィンドウ関数と WITH（再帰を含む）で1つの問い合わせに書ける
- 枠（ROWS と既定の RANGE）とピア（並びが同じ行）の違いを説明し、記録のない日や同点で答えが変わる落とし穴を避けられる
- ウィンドウ関数を自分で計算するプログラムを書き、SQL の結果と突き合わせられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/03-window/tools/sample_db.py` | 最初からある。小さな練習データ（SQLite）を作る。チェックもこのデータを使う |
| `07-db/03-window/tools/run_sql.py` | 最初からある。reports.sql の問い合わせを1つ動かして表示する |
| `07-db/03-window/tools/bench.py` | 最初からある。PostgreSQL の大きなデータで、書き方ごとの速さを測る |
| `07-db/03-window/review/yamada_report.sql` | 最初からある（`A01-DB-003-R1`で調べる） |
| `07-db/03-window/reports.sql` | 自分で作る（`A01-DB-003-H1`） |
| `07-db/03-window/window.py` | 自分で作る（`A01-DB-003-H2`） |

## 案件の場面

!!! case "相談　店長会議の資料を、毎回手で作っている"

    **店長より：**
    毎週、表計算ソフトで前日比や7日の平均、店ごとの売れ筋の上位3つを計算しています。半日かかります。

    **北村CTOより：**
    SQL のウィンドウ関数なら、1つの問い合わせで出せます。山田さんが AI に書いてもらった SQL もありますが、数字が本当に合っているかを確かめてから使いましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    壁に日ごとのレシートが1列に並んでいます。木の枠を壁に当てると、枠の中の数枚だけが見えます。

    - 枠を1枚ずつ右にずらしながら、枠の中の平均を書きとめる（移動平均）
    - 枠の左端を壁の端に固定して、右端だけずらす（累計）
    - レシートを店ごとの山に分けてから、山ごとに同じことをする（PARTITION BY）

    **例えが合わないところ：** 壁のレシートは1日1枚ですが、データでは同じ日の行が何行もあったり、記録のない日があったりします。枠が「何行」なのか「どの日まで」なのかで、答えが変わります。

![壁にレシートが並ぶ。2人が大きな木の枠を持つ。枠の中には、数枚のレシートが見える。右の人は、レシートを山に分けている。机のメモには、上がっていく線のグラフがある](img/window.webp)
<p class="fig-caption">枠をずらしながら、枠の中だけで計算する。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| GROUP BY | 同じ値の行をまとめて、1 行の合計や平均にする |
| ORDER BY | 行の並び順を決める |
| 副問い合わせ | 問い合わせの中に、別の問い合わせを書く |
| NULL | 値がないこと。NULL を足すと、答えも NULL |
| 日付の表 | 記録のない日は、表に行がない。数えるときに気をつける |

### ウィンドウ関数

`関数(列) over (partition by 区切り order by 並び 枠)` と書きます。`group by` と違い、行の数は減りません。どの行にも「窓の中の行で計算した値」が横に足されます。

| 関数 | 計算すること |
|---|---|
| `row_number()`・`rank()`・`dense_rank()` | 並びの中の番号。同点のとき、row_number はどちらかを先に、rank は同じ順位で次を飛ばし、dense_rank は飛ばさない |
| `lag(列, n)`・`lead(列, n)` | n 行前・n 行後の値。「前の日」ではなく「前の行」 |
| `sum`・`avg`・`count` など | 枠の中の行で集計する |
| `first_value`・`last_value` | 枠の最初・最後の行の値 |

![日ごとの売上の行の並びの上に、今の行から2行前までの行の枠と、既定の枠（最初から同じ日の行まで）、店ごとの区切りを重ねた図](img/window-frame.svg)
<p class="fig-caption">どの行を窓に入れるかで、答えが変わる。</p>

### 枠とピア

`order by` だけを書いたときの既定の枠は、`range between unbounded preceding and current row` です。「最初から、今の行と並びが同じ行（ピア）まで」なので、同じ日の行が何行あっても、同じ累計になります。行の数で決めたいときは `rows between …` と書きます。`order by` がなければ、枠はパーティション全体です。

### WITH と、問い合わせが処理される順

WITH は、問い合わせに名前を付け、次の問い合わせから表のように使う書き方です。ウィンドウ関数は WHERE より後に計算されるので、その結果で行を選ぶには、WITH で一度包んで外側で選びます。`with recursive` は、自分自身を参照して、上司から部下へのような木をたどれます。

![SQLが処理される順を、FROM・WHERE・GROUP BY・HAVING・ウィンドウ関数・SELECT・ORDER BY・LIMITの8つの箱で左から右に並べた図](img/window-order.svg)
<p class="fig-caption">書いた順ではなく、処理される順で考える。</p>

!!! question "考えてみよう　`A01-DB-003-Q1`"

    - 店ごとの売れ筋の上位3つを出すとき、`row_number`・`rank`・`dense_rank` のどれを使うかで、結果の行の数が変わることがあります。どんなときでしょうか。会議の資料には、どれが合っていますか。
    - 記録のない日がある売上で、`lag(sales)` を「前日の売上」として使うと、何が起きますか。どうすれば本当の前日と比べられますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ウィンドウ関数 | 行を減らさずに、ある行のまわりの行（窓）を使って計算する関数。`over (…)` を付けて書く |
| <span class="term-star">★</span>枠（フレーム） | 窓の中で、今の行の計算に使う行の範囲。`rows between …` は行の数で、既定の `range` は並びの値で決める |
| <span class="term-star">★</span>WITH（共通テーブル式） | 問い合わせに名前を付けて、次の問い合わせから表のように使う書き方。`with recursive` で木をたどれる |
| ☆ピア | 並び（order by）の値が同じ行どうし。既定の枠では、ピアは同じ値になる |
| ☆PARTITION BY | 窓を区切る列。店ごと・会員ごとに、別々に計算する |
| ☆カレンダーの表 | 日付を1日1行で並べた表。記録のない日を埋めるのに使う |

## 自分で作ろう　`A01-DB-003-H1`

**作るファイル：** `07-db/03-window/reports.sql`（作業フォルダ`1-workspace`の中）

```bash title="一般形"
sqlite3 データベースのファイル ".schema"   # 表の作りを表示する（"SQL" を書けば、それを実行する）
```

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 07-db/03-window/tools/sample_db.py
sqlite3 07-db/03-window/out/sample.db ".schema"
touch 07-db/03-window/reports.sql
```

問い合わせは、`-- name: 名前` の行で区切って、1つのファイルに5つ書きます。SQLite と PostgreSQL のどちらでも動く書き方にします（日付の計算をしない・0 で割らない）。

<!-- design:07-db/03-window/reports.sql -->
| 名前 | 列（この順） | すること |
|---|---|---|
| `day_over_day` | store_id, day, sales, prev_sales, diff_pct | 全部の店 × カレンダーの全部の日（売上の記録がない日は 0）。prev_sales はカレンダーの前日の売上（最初の日は NULL）、diff_pct は `round(100.0 * (sales − prev_sales) / prev_sales, 1)`。prev_sales が NULL か 0 なら NULL。店・日の順 |
| `moving_avg_7` | store_id, day, sales, avg7 | 上と同じく 0 で埋めた売上と、今日を含む7日（最初の6日は、あるだけ）の平均を `round(…, 1)`。店・日の順 |
| `top3_products` | store_id, product, qty, rn | 店ごとに qty の多い順（同じなら product の名前の順）に番号を付け、1〜3 だけ。店・番号の順 |
| `abc` | product, qty, cum_pct, class | 品物ごとの合計 qty を多い順（同じなら名前の順）に並べ、1行ずつ足した累計の割合（%）を `round(…, 1)`。class は丸める前の割合が 70 以下で A、90 以下で B、ほかは C |
| `chain` | id, name, depth, path | 上司のいない人（depth 0）から部下へたどり、path は `北村 > 大川 > 山田` の形。id の順 |
<!-- /design -->

```bash
python 07-db/03-window/tools/run_sql.py day_over_day
python check.py A01-DB-003-H1
```

## 自分で作ろう　`A01-DB-003-H2`

**作るファイル：** `07-db/03-window/window.py`

<!-- design:07-db/03-window/window.py -->
| 作るもの | すること |
|---|---|
| `window(rows, func, arg=None, partition_by=(), order_by=(), frame=None, offset=1, default=None)` | rows（辞書のリスト）の各行に、関数の値を計算し、rows と同じ順のリストで返す。func は row_number・rank・dense_rank・lag・sum・avg・count・first_value・last_value（ほかは ValueError） |
| order_by | `[(列, desc)]`。前の列から順に比べる |
| frame | None（既定：order_by があれば最初から今の行のピアまで、なければパーティション全体）か `("rows", 始まり, 終わり)`。始まり・終わりは今の行からの位置（−2 は2行前、0 は今の行、None は端） |
| 集計 | sum・avg は NULL（None）を除いて計算し、残りがなければ None。count は None 以外の数。lag は offset 行前の arg の値、なければ default |
<!-- /design -->

```bash
python check.py A01-DB-003-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 07-db/03-window/tools/bench.py
python 07-db/03-window/tools/run_sql.py top3_products --pg
```

| 試したこと | 結果（PostgreSQL 18.7。サーバーの中での実行の時間） |
|---|---|
| 累計（日の売上 29,200 行）：ウィンドウ関数／自分自身とつなぐ | 7.9 ms／2,201.4 ms |
| 店ごとの上位3つ（品物の売上 12,000 行）：ウィンドウ関数／行ごとの副問い合わせで数える | 3.9 ms／391.7 ms |
| 7日の移動平均：ウィンドウ関数／行ごとの副問い合わせ | 10.0 ms／124.8 ms |
| 同じ日の注文 169 行の累計：既定の枠／rows の枠 | 違う値が 1 種類（全部同じ累計）／169 種類 |
| 模範解答の reports.sql：day_over_day・moving_avg_7・top3_products・abc・chain | 24.0・19.1・4.0・1.4・2.7 ms（社員 3,000 人の木） |

![3つの計算を、ウィンドウ関数と使わない書き方で比べた横棒グラフ。累計は7.9ミリ秒と2,201ミリ秒、上位3つは3.9ミリ秒と392ミリ秒、移動平均は10ミリ秒と125ミリ秒](img/window-speed.svg)
<p class="fig-caption">行ごとに表をもう一度読む書き方は、行が増えると急に遅くなる。</p>

!!! question "考えてみよう　`A01-DB-003-Q2`"

    - 自分自身とつなぐ累計は、ウィンドウ関数の約280倍かかりました。店の数と日の数が倍になると、それぞれの時間はどう変わると考えられますか。
    - `last_value(sales) over (partition by store_id order by day)` は、月末の売上を返しません。なぜでしょうか。どう書けば返しますか。

!!! info "現場では"

    ダッシュボードの集計は、ウィンドウ関数で書いた問い合わせを、ビューやマテリアライズドビューにして使い回すことがよくあります。データベースによって、日付の計算や 0 で割ったときの動き（PostgreSQL はエラー、SQLite は NULL）が違うので、移すときはテストで同じ答えになるかを確かめます。
    `EXPLAIN` で見ると、ウィンドウ関数は `WindowAgg` という節になり、その下で並べ替え（`Sort`）が行われます。同じ `over (…)` を何度も書くときは、`window w as (…)` で名前を付けると、読みやすくなります。

## AIの仕事を確かめよう

```text
店ごとの日の売上から、前日比と7日の移動平均を出す SQL を書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 記録のない日を考えているか | `lag` や `rows between 6 preceding` だけなら「前の行」「7行」になる。休みの日を入れた練習データで、手で計算した値と比べる |
| 枠を書いているか | `order by` だけの集計は、既定の range の枠。同じ日の行があると答えが変わる |
| 0 で割らないか | 前日が 0 のとき、PostgreSQL ではエラーになる（`nullif`） |

## レビューしよう　`A01-DB-003-R1`

山田さんの SQL：`07-db/03-window/review/yamada_report.sql`

- まず練習データで動かしてみてください（下のコマンド）。動かないところ、動いても数字が意図と違うところを、列ごとに挙げてください。数字の違いは、手で計算して示してください。
- 直した SQL を書いてください。

```bash
sqlite3 07-db/03-window/out/sample.db < 07-db/03-window/review/yamada_report.sql
```

## Claudeと答え合わせしよう

```text
A01-DB-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ウィンドウ関数は、行を減らさずに、窓の中の行で計算する。PARTITION BY・ORDER BY・枠の3つで窓が決まる
    - 既定の枠は「最初から、今の行のピアまで」。行の数で決めたいときは rows と書く
    - lag は「前の行」、rows は「行の数」。日付で考えたいときは、カレンダーで埋めてから計算する
    - ウィンドウ関数の結果で選ぶときは、WITH で包んで外側で選ぶ

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 記録のない日が出てこない | カレンダーの表と店を `cross join` し、売上を `left join` しているか |
| 前日比が「前の記録のある日」と比べている | カレンダーの前日（`lag(day) over (order by day)` を calendar で）とつないでいるか |
| 上位3つが4行になる | 同点のとき rank は同じ順位になる。row_number と、同点のときの並び（product）を書いたか |
| 累計の割合で、同じ数の品物が同じ値になる | 枠を `rows between unbounded preceding and current row` にしたか |
| window.py の rank が SQLite と合わない | ピア（order_by の値がすべて同じ行）は同じ順位。最初のピアの位置＋1 |

!!! next "次のレベル"

    次の `A01-DB-004` では、同時に注文が入ったときのロックとデッドロックを、2つの接続で再現して確かめます。
