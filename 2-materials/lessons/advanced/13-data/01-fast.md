---
id: A01-DATA-001
title: 大きなデータを速く（Parquet・Polars・DuckDB）
level: 上級
area: データ
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  polars: "2.2.0"
  duckdb: "2.0.1"
sources:
  - title: "Apache Parquet：Concepts"
    url: "https://parquet.apache.org/docs/concepts/"
  - title: "Polars User Guide：Lazy API"
    url: "https://docs.pola.rs/user-guide/concepts/lazy-api/"
  - title: "Polars User Guide：Optimizations"
    url: "https://docs.pola.rs/user-guide/lazy/optimizations/"
  - title: "DuckDB：Reading and Writing Parquet Files"
    url: "https://duckdb.org/docs/stable/data/parquet/overview"
  - title: "DuckDB：Querying Parquet Metadata"
    url: "https://duckdb.org/docs/stable/data/parquet/metadata"
  - title: "DuckDB：Hive Partitioning"
    url: "https://duckdb.org/docs/stable/data/partitioning/hive_partitioning"
---

# 大きなデータを速く（Parquet・Polars・DuckDB）

## このページでできるようになること

- 同じ問いを、標準ライブラリ・Polars・DuckDB で解き、答えが同じことを確かめてから、時間とメモリを測って比べられる
- CSV を Parquet にして、行グループと列ごとの大きさを中から見て、読まずに済むところを数えられる
- 並べ方・分け方・圧縮を、よく使う問いに合わせて選べる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `13-data/01-fast/tools/make_sales.py` | 最初からある。全店舗の 1 年分の売上の明細を作る（作り物、500 万行・約 240 MB） |
| `13-data/01-fast/tools/bench.py` | 最初からある。自分の 2 つのファイルで、8 つのやり方を測る |
| `13-data/01-fast/fixtures/sales_small.csv` | 最初からある。同じ形の、2 万行の小さなデータ（チェックで使う） |
| `13-data/01-fast/review/yamada_data_plan.md` | 最初からある。山田さんの案（`A01-DATA-001-R1`で調べる） |
| `13-data/01-fast/columnar.py` | 自分で作る（`A01-DATA-001-H1`） |
| `13-data/01-fast/layout.py` | 自分で作る（`A01-DATA-001-H2`） |

## 案件の場面

!!! case "相談　毎朝の集計が、終わるまで待てません"

    **鈴木さん（データ）より：**
    120 店舗の 1 年分の売上の明細が、CSV で 500 万行あります。毎朝「先月の店舗ごとの売上」を Python で集計していますが、遅くて、ほかの集計も増やせません。

    **山田さんより：**
    メモリの大きいサーバーを借りれば、全部読みこめて速くなりますよね。

    **黒田さん（DB）より：**
    まず、何に時間がかかっているかを測りましょう。読む量そのものを減らせるかもしれません。

## まずイメージをつかもう

!!! analogy "例えると"

    倉庫で「8 月のコーヒーの売上」を調べる場面です。

    - CSV は、1 日ごとの箱に、その日の品物が全部まざって入っている。8 月のコーヒーだけほしくても、全部の箱を開ける
    - Parquet は、品物の種類ごとに縦の引き出しがあり、月ごとの段に分かれている。8 月の段の、要る引き出しだけを開ける
    - 引き出しの前には「この段は 8/1〜8/14」と札がある。札を見れば、開けずに飛ばせる
    - 同じものが続く引き出しは、「コーヒーが 300 個」と書くだけで済み、小さくなる

    **例えが合わないところ：** 本物の倉庫と違い、Parquet は 1 つのファイルです。引き出しや札は、ファイルの中の場所と、最後に書かれた目次（メタデータ）で表します。

![左は箱の山を汗をかいて探す人。右は同じ種類ごとに引き出しが縦に並ぶ棚から、2つだけ引き出す人](img/fast.webp)
<p class="fig-caption">全部を開けるか、要る引き出しだけを開けるか。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| CSV | 1 行に 1 件、列をカンマで区切る文字のファイル。読むには、文字を数に直す必要がある |
| Parquet | 列ごとにまとめて、型と圧縮つきで保存するファイルの形（中級で使った） |
| Polars と DuckDB | 列の形で計算する道具。Polars は Python の DataFrame、DuckDB は SQL で問い合わせる |
| 遅延評価 | すぐ計算せず、全体の問いを見てから、まとめて計算すること |
| メモリと速さ | 全部をメモリに載せると速いことが多いが、載らなければ動かない |

### Parquet の中

Apache Parquet のドキュメントは、ファイルを次の入れ子で説明しています。

- ファイルは、1 つ以上の行グループ（何万行かずつの、行の区切り）でできている
- 行グループは、列ごとに 1 つずつ、列のかたまり（column chunk）を持つ
- 列のかたまりは、さらにページに分かれる

列ごとにまとまっているので、問いに要る列だけを読めます。DuckDB の `parquet_metadata` を使うと、行グループごとの各列の最小・最大（統計）が見えます。DuckDB は、条件をファイルを読む段階に押しこみ（フィルターのプッシュダウン）、この情報（ゾーンマップ）で、ファイルの一部を読まずに飛ばせると説明しています。

![CSVは行ごとに全部の列が並び、全部読む。Parquetは行グループごとに列がまとまり、要る4列と8月を含む組だけを読む](img/fast-layout.svg)
<p class="fig-caption">要る列だけ・要る行グループだけを読む。</p>

### 遅延評価で、読む量を減らす

Polars のドキュメントは、たいていの場合、遅延（lazy）の API を勧めています。問い全体を見てから計画を立てられるからです。最適化の例として、次が挙げられています。

| 最適化 | 中身 |
|---|---|
| 条件の押しこみ（predicate pushdown） | 条件を、できるだけ早く、ファイルを読む段階でかける |
| 列の押しこみ（projection pushdown） | 要る列だけを、ファイルを読む段階で選ぶ |

`explain()` で、どんな計画になったかを見られます。DuckDB も、SQL を同じように計画してから動かします。

### 分けて置く（Hive パーティション）

`month=2026-08/` のようにフォルダの名前に値を入れて、ファイルを分ける形です。DuckDB は、分けた列への条件をファイルの選び方に押しこみ、要らないファイルを読まないと説明しています。

!!! question "考えてみよう　`A01-DATA-001-Q1`"

    - 標準ライブラリの `csv` で 1 行ずつ読む方法は、遅いのに、メモリをほとんど使いません。Polars で CSV を全部読む方法は、速いのに、たくさんメモリを使います。それぞれ、なぜですか。
    - 山田さんの「メモリの大きいサーバーを借りる」は、何を解決し、何を解決しませんか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>列指向 | データを列ごとにまとめて置く形。要る列だけを読め、同じ型が並ぶので縮みやすい |
| <span class="term-star">★</span>行グループ | Parquet の中の、何万行かずつの区切り。列ごとに最小・最大などの統計を持つ |
| <span class="term-star">★</span>プッシュダウン | 条件や要る列を、ファイルを読む段階に押しこみ、読む量を減らすこと |
| ☆遅延評価（lazy） | 問い全体を見てから計画を立て、まとめて計算すること |
| ☆パーティション | 列の値（月など）でファイルやフォルダを分けて置くこと |
| ☆辞書エンコード | 同じ値が何度も出る列を、番号と辞書に置きかえて小さくすること |

## 自分で作ろう　`A01-DATA-001-H1`

**作るファイル：** `13-data/01-fast/columnar.py`（作業フォルダ`1-workspace`の中。`polars` と `duckdb` を使う）

問い：ある月（`"2026-08"` など）の、店舗ごとの売上（qty × price）の上位 n 店。答えは `[(store_id, 売上), …]`（売上の大きい順。同じなら store_id の小さい順）。

<!-- design:13-data/01-fast/columnar.py -->
| 作るもの | すること |
|---|---|
| `month_range(month)` | `"2026-08"` → `(date(2026, 8, 1), date(2026, 9, 1))`。12 月は次の年の 1 月まで |
| `top_stores_python(csv_path, month, n=5)` | 標準ライブラリの `csv` で、1 行ずつ読んで数える |
| `top_stores_polars(path, month, n=5, lazy=True)` | lazy なら `scan_csv`・`scan_parquet`、そうでなければ `read_*`。フォルダなら、月で分けた Parquet として読む |
| `top_stores_duckdb(path, month, n=5)` | SQL で。CSV・Parquet・月で分けたフォルダの、どれでも読む |
| `to_parquet(csv_path, out_path, compression="zstd", row_group_size=100_000, sort_by=None)` | Parquet にして、ファイルのバイト数を返す。sort_by があれば並べてから書く |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DATA-001-H1
```

## 自分で作ろう　`A01-DATA-001-H2`

**作るファイル：** `13-data/01-fast/layout.py`（`duckdb` の `parquet_metadata` を使う）

<!-- design:13-data/01-fast/layout.py -->
| 作るもの | すること |
|---|---|
| `row_groups(path, column="date")` | `[(row_group_id, 行の数, 最小, 最大)]`（最小・最大は `stats_min_value`・`stats_max_value` の文字のまま） |
| `skippable(groups, lo, hi)` | `[lo, hi)` と重ならない行グループの数 |
| `rows_to_read(groups, lo, hi)` | 飛ばせない行グループの、行の数の合計 |
| `bytes_by_column(path)`・`column_share(path, columns)` | 列ごとの圧縮後のバイト数（大きい順）。いくつかの列が占める割合（小数 4 桁） |
| `write_partitioned(csv_path, out_dir)` | `month=2026-01/` のようなフォルダに分けて書き、できた Parquet のファイルの数を返す |
<!-- /design -->

```bash
python check.py A01-DATA-001-H2
```

## 測ってみよう

```bash
python 13-data/01-fast/tools/make_sales.py    # out/sales.csv（500 万行）を作る
python 13-data/01-fast/tools/bench.py         # Parquet を作ってから、8 つのやり方を測る
```

`bench.py` は、まず 8 つの答えが同じことを確かめます。答えが違えば、速くても意味がありません。

![Pythonのcsvは3.7秒でメモリはほぼ増えない。PolarsでCSVを全部読むと82msで802MB。Parquetにすると2〜10msで36〜77MB](img/fast-bench.svg)
<p class="fig-caption">いちばん効いたのは、道具を変えることより、ファイルの形を変えること。</p>

- 標準ライブラリの `csv` は 3,722ms。1 行ずつ文字を読み、数に直すので遅いが、持つのは店舗ごとの合計だけで、メモリはほとんど増えない
- Polars で CSV を全部読むと 82ms で、メモリは 802MB 増えた。lazy にすると 50ms・387MB。要る列と行だけを残せるので、どちらも減った
- Parquet にすると、Polars の lazy は 1.9ms・77MB、DuckDB は 8.4ms・36MB。CSV の文字を数に直す仕事がなくなり、要る列と行グループだけを読む
- 数値は、筆者の Mac での 2 回目の実行（ファイルが OS のキャッシュに載った状態）。自分のパソコンで測った値と比べよう

![列ごとの大きさは会員番号が34%で最大。日付は並んでいるので7KB。店舗名は文字でも店舗IDとほぼ同じ](img/fast-columns.svg)
<p class="fig-caption">列ごとに縮み方が違う。並びと値の種類の数で決まる。</p>

- 243MB の CSV が、Parquet（zstd）で 30.8MB（約 8 分の 1）。圧縮しないと 41.3MB
- 問いに要る 4 列（date・store_id・qty・price）は、ファイルの 28%。残りの 72% は読まない
- 日付の順に並んだファイルは、50 個の行グループのうち 43 個を 8 月では飛ばせ、読むのは 70 万行（14%）だった
- 店舗の順に並べ直したファイルは 22.2MB と、さらに小さくなった。でも、どの行グループにも 1 年分の日付が入るので、8 月で飛ばせる行グループは 0 個
- 月で分けたフォルダは 12 ファイル・31.9MB。この大きさでは、DuckDB の 3 つの Parquet の差は 1〜2ms で、接続などの決まった時間に隠れる。データが 100 倍になると、飛ばせるかどうかの差が大きくなる

!!! question "考えてみよう　`A01-DATA-001-Q2`"

    - 店舗の順に並べたファイルは小さいのに、8 月の集計では 1 つも飛ばせませんでした。店舗ごとの調べものと、月ごとの集計の両方があるとき、どう置きますか。
    - store_name の列は、毎行に同じような文字が入っているのに、store_id とほぼ同じ大きさでした。なぜですか。

!!! info "現場では"

    データレイクでは、Parquet を日付などで分けて、クラウドのストレージに置くことがよくあります。分けすぎて小さなファイルが何万もできると、ファイルを開く手間が増えて遅くなります。問いでよく使う条件と、1 ファイルの大きさの両方を見て、分け方を決めます。
    速さを比べるときは、答えが同じことを先に確かめ、何回か測ります。1 回目はファイルがキャッシュに載っていないので、遅く出ます。

## AIの仕事を確かめよう

```text
500 万行の売上の CSV から、先月の店舗ごとの売上を速く集計してください。
```

| 確かめること | どう確かめるか |
|---|---|
| 答え | 今までのやり方と、同じ答えになるか。小さなデータで比べたか |
| 読む量 | 全部を読みこんでから絞っていないか。lazy や SQL で、要る列と行だけを読んでいるか |
| ファイルの形 | 毎朝読むなら、Parquet にしておくことを考えているか。並べ方は、よく使う問いに合っているか |
| 測り方 | 時間とメモリを、何回か測っているか。1 回目と 2 回目を区別しているか |
| 型 | 売上の掛け算で、小さな整数の型があふれないか（qty は 8 ビット） |

## レビューしよう　`A01-DATA-001-R1`

山田さんの案：`13-data/01-fast/review/yamada_data_plan.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `columnar.py`・`layout.py` と測った結果を使って説明してください。
- 正しい案に直してください。

## Claudeと答え合わせしよう

```text
A01-DATA-001-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 速くする前に、答えが同じことを確かめる。それから、時間とメモリを何回か測る
    - いちばん効くのは、読む量を減らすこと。列の形（Parquet）と、要る列・行だけを読む仕組み（プッシュダウン）
    - 行グループの最小・最大で飛ばせるかは、並び順で決まる。よく使う条件の列で並べるか、分ける
    - 全部をメモリに載せるのは、最後の手段。lazy や SQL に、計画を任せる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 売上の合計がおかしい（負になる・小さい） | qty（8 ビット）× price の前に、64 ビットの整数に直しているか |
| Polars で日付の比べがうまくいかない | `scan_csv` で `try_parse_dates=True` を付けたか。文字と日付を比べていないか |
| 答えの順番がほかのやり方と違う | 同じ売上のとき、store_id の小さい順にしているか |
| `skippable` がいつも 0 | 最小・最大を文字のまま比べているか。lo・hi も `"2026-08-01"` の形の文字か |
| `bench.py` で `out/sales.csv` がないと言われる | 先に `make_sales.py` を実行したか |

!!! next "次のレベル"

    次の `A01-DATA-002` では、データの品質を守ります。壊れたデータが入ってきたとき、スキーマと検査で入り口で止める方法を作ります。
