---
id: A01-COMP-003
title: 並行と並列（スレッド・プロセス・asyncio・GIL）
level: 上級
area: コンピュータ
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  python_free_threading: "3.14t"
sources:
  - title: "Python：threading（GIL についての注意）"
    url: "https://docs.python.org/3/library/threading.html"
  - title: "Python：concurrent.futures"
    url: "https://docs.python.org/3/library/concurrent.futures.html"
  - title: "Python：asyncio の同期（Semaphore）"
    url: "https://docs.python.org/3/library/asyncio-sync.html"
  - title: "Python HOWTO：Python support for free threading"
    url: "https://docs.python.org/3/howto/free-threading-python.html"
  - title: "PEP 779：Criteria for supported status for free-threaded Python"
    url: "https://peps.python.org/pep-0779/"
---

# 並行と並列（スレッド・プロセス・asyncio・GIL）

## このページでできるようになること

- 待つ仕事と CPU の仕事を見分け、スレッド・プロセス・asyncio のどれを使うかを、測った結果で選べる
- GIL のある Python と、フリースレッド版（GIL なし）の違いを、測って説明できる
- 鍵（ロック）・鍵をとる順・同時に動かす数の上限・待ち時間の上限で、こわれない並行の処理を書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `01-comp/03-concurrency/tools/stores.py` | 最初からある。40 店のサーバーのまね（待つ仕事）と、明細の集計（CPU の仕事） |
| `01-comp/03-concurrency/tools/bench.py` | 最初からある。自分の 2 つのファイルで測る。`--both` で GIL あり・なしの両方 |
| `01-comp/03-concurrency/review/yamada_batch_plan.md` | 最初からある。山田さんの案（`A01-COMP-003-R1`で調べる） |
| `01-comp/03-concurrency/pools.py` | 自分で作る（`A01-COMP-003-H1`） |
| `01-comp/03-concurrency/shared.py` | 自分で作る（`A01-COMP-003-H2`） |

前のレッスン（`A01-COMP-002`）で、メモリの近さが速さを決めることを測りました。このレッスンでは、CPU をいくつも使うと、何が速くなり、何がこわれるかを測ります。

## 案件の場面

!!! case "相談　夜の集計のバッチが遅い"

    **鈴木さん（データ）より：**
    毎晩、40 店のサーバーに売上を聞いて、明細を集計しています。全部で 7 秒ほどかかり、店が増えると、もっと遅くなりそうです。

    **山田さんより：**
    スレッドを 100 本にすれば、100 倍速くなりますよね。

    **黒田さん（DB）より：**
    「待つ仕事」と「計算する仕事」で、効く方法が違います。数をみんなで増やすところは、こわれないように守りましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    カフェの厨房です。

    - やかんとトースターを 1 人で同時に見張れる。待つあいだに次をしかけられる（並行・待つ仕事）
    - 野菜を切るのは手が要る。1 人で何本も包丁を持てないので、人を増やす（並列・CPU の仕事）
    - ただし、作業台が 1 つで「1 人ずつしか使えない」決まり（GIL）があると、人を増やしても交代で切るだけ
    - みんなで 1 冊のノートに数を書きこむと、同時に書いて 1 つ消えることがある。ノートに錠を付ける（ロック）

    **例えが合わないところ：** 厨房の人はみんな同じ速さとは限りませんが、パソコンのコアも同じです。このレッスンのパソコンには、速いコアと、省電力のコアが混ざっています。

![左の人は温まるのを待つやかんやトースターを同時に見張る。真ん中では何人かが並んで切るが、横の小さな台の人は遅い。右では2人が錠の付いた1冊のノートに同時に手を伸ばす](img/concurrency.webp)
<p class="fig-caption">待つ仕事は重ねる。計算は人を増やす。共有するものは守る。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| プロセス | 動いているプログラム。メモリは、ほかのプロセスと分かれている |
| スレッド | 1 つのプロセスの中で動く流れ。メモリを共有する |
| 待つ仕事（I/O バウンド） | 通信・ディスクの返事を待つ時間が長い。CPU はほとんど使わない |
| CPU の仕事（CPU バウンド） | 計算そのものに時間がかかる |
| コア | 計算をする部品。コアの数だけ、本当に同時に計算できる |

### Python の 4 つの道具

| 道具 | 向く仕事 | 中身 |
|---|---|---|
| スレッド（`ThreadPoolExecutor`） | 待つ仕事 | Python の説明では、GIL のある CPython では一度に 1 つのスレッドしか Python のコードを動かせない。それでも待つ仕事には、スレッドは今も適した方法としている |
| プロセス（`ProcessPoolExecutor`） | CPU の仕事 | `multiprocessing` を使い、GIL を避けられる。起動と、データの受け渡しに手間がかかる |
| asyncio | たくさんの待つ仕事 | 1 つのスレッドで、待っているあいだに別の仕事を進める。`Semaphore` で同時に動かす数を絞れる |
| フリースレッド版（3.14t） | CPU の仕事をスレッドで | GIL を外した CPython。PEP 779 で、3.14 から正式に支える（ただし選んで入れるもの）ことになった |

フリースレッド版の Python の説明では、`sys._is_gil_enabled()` で GIL が本当に外れているかを確かめられます。対応していない C の拡張を読みこむと、GIL がまた有効になることがあります。1 つのスレッドの速さは少し落ち、pyperformance では平均 1%（macOS の aarch64）〜 8% ほどとしています。

!!! question "考えてみよう　`A01-COMP-003-Q1`"

    - 40 店に売上を聞く仕事と、明細を集計する仕事は、それぞれ「待つ仕事」と「CPU の仕事」のどちらですか。GIL のある Python で、スレッドを使うと速くなるのはどちらですか。
    - CPU が 10 個あるとき、仕事を 10 個に分ければ 10 倍速くなると言えますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>並行と並列 | 並行は、待ちを重ねて全体を早く終えること。並列は、いくつもの CPU で同時に計算すること |
| <span class="term-star">★</span>GIL | CPython で、一度に 1 つのスレッドしか Python のコードを動かせないようにする鍵 |
| <span class="term-star">★</span>競合状態とロック | 同時に書いて結果がこわれること。ロックで、一度に 1 つだけが触るようにする |
| ☆デッドロック | 2 つが、お互いの鍵を待って止まること。鍵をとる順をそろえて防ぐ |
| ☆アムダールの法則 | 並列にできない部分が、速さの上限を決める。倍率 ＝ 1 ÷ ((1 − p) ＋ p ÷ n) |
| ☆セマフォ | 同時に使える数を数える仕組み。同時に動かす数の上限に使う |

## 自分で作ろう　`A01-COMP-003-H1`

**作るファイル：** `01-comp/03-concurrency/pools.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:01-comp/03-concurrency/pools.py -->
| 作るもの | すること |
|---|---|
| `run_serial(fn, items)` | 順に 1 つずつ。結果のリスト |
| `run_threads(fn, items, workers)` | `ThreadPoolExecutor`。結果は items の順 |
| `run_processes(fn, items, workers)` | `ProcessPoolExecutor`。fn はモジュールの一番外の関数 |
| `run_async(afn, items, limit)` | `asyncio.Semaphore(limit)` で同時に limit 個まで。`asyncio.gather` で items の順に |
| `amdahl(p, n)`・`timed(fn, *args)` | アムダールの法則の倍率。(かかった秒, 結果) |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-COMP-003-H1
```

## 自分で作ろう　`A01-COMP-003-H2`

**作るファイル：** `01-comp/03-concurrency/shared.py`（標準ライブラリだけ）

<!-- design:01-comp/03-concurrency/shared.py -->
| 作るもの | すること |
|---|---|
| `count_unsafe(n_threads, n_each)` | n_threads 本で 1 つの数を、鍵なしで n_each 回ずつ増やし、最後の数を返す |
| `count_locked`・`count_local` | 1 回ごとに鍵をかける。それぞれ自分の分を数え、最後に 1 回だけ鍵をかけて足す |
| `Account(id, balance)`・`transfer(a, b, amount)` | 口座ごとの鍵。2 つの鍵を、いつも id の小さい順にとる |
| `run_transfers(accounts, plan, n_threads)` | plan を n_threads 本に分けて流し、10 秒以内に全部終われば True |
| `fetch_all(afn, items, timeout, limit=20)` | 同時に limit 個まで。timeout 秒で返らないものは諦め、`({item: 結果}, [諦めた item])` |
<!-- /design -->

```bash
python check.py A01-COMP-003-H2
```

## 測ってみよう

フリースレッド版は、`uv python install 3.14t` で入れられます（このレッスンでは入れなくても、GIL のある Python だけで測れます）。

```bash
python 01-comp/03-concurrency/tools/bench.py --both
```

![待つ仕事はスレッドやasyncioで待ちを重ねられる。CPUの仕事はGILのあるスレッドでは交代になり、プロセスかGILなしなら同時に動く](img/conc-timeline.svg)
<p class="fig-caption">待つ仕事は重ねられる。CPU の仕事は、本当に同時に動かせる道具が要る。</p>

![待つ仕事は順に4.73秒がスレッドで0.38秒、asyncioで0.29秒。CPUの仕事はGILありのスレッドで速くならず、プロセスとGILなしのスレッドで速くなるが、8つ並べても2倍あまり](img/conc-bench.svg)
<p class="fig-caption">道具を仕事に合わせる。並べる数を増やしても、理想どおりには速くならない。</p>

- 店 40 軒に聞く仕事は、順に 4.73 秒、スレッド 16 本で 0.38 秒、asyncio（同時に 20）で 0.29 秒。待ちを重ねただけで 12〜16 倍
- 明細の集計（CPU の仕事）は、GIL のある Python で順に 2.02 秒、スレッド 8 本で 2.75 秒（遅くなった）、プロセス 8 つで 1.32 秒
- フリースレッド版では、順に 1.80 秒、スレッド 8 本で 1.18 秒。GIL がないので、スレッドでも速くなった
- 8 つ並べても 2.2〜2.3 倍。このパソコンの速いコアは 4 つで、残りの 6 つは省電力のコアです。ほかのプログラムも動いていて、測るたびに数字が揺れました。理由を 1 つに決めるには、さらに測る必要があります

![鍵なしで増やすと、GILありでは160万で合ったが、GILなしでは26万あまりに減った。鍵ありと自分の分を足す方法は160万で正しい](img/conc-race.svg)
<p class="fig-caption">GIL が隠していた誤りが、GIL を外すと表に出る。</p>

- 8 本 × 20 万回、鍵なしで 1 つの数を増やすと、GIL のある Python では 160 万で合った。フリースレッド版では 264,818 で、8 割以上を数え落とした
- `n += 1` は「読む・足す・書く」に分かれる。2 本が同じ値を読むと、1 回分が消える。GIL のある Python で合ったのは、たまたまで、保証ではない
- 鍵ありは正しいが遅い（フリースレッド版で 0.56 秒）。それぞれ自分の分を数えて最後に足すと、正しくて速い（0.008 秒）

!!! question "考えてみよう　`A01-COMP-003-Q2`"

    - 集計の仕事の 90% が並列にでき、10% はできないとき、8 つに分けると最大で何倍になりますか。CPU がいくらあっても超えられない倍率は何倍ですか。
    - 店への問い合わせを、asyncio で 1,000 軒同時に送ると、自分と相手に何が起きますか。

!!! info "現場では"

    待つ仕事には asyncio かスレッド、CPU の仕事にはプロセス、と分けるのが今の基本です。フリースレッド版は、使うライブラリが対応しているかを確かめてから選びます。
    共有するものを減らす（自分の分を数えて、最後にまとめる）のが、速くて安全ないちばんの方法です。ロックは、どうしても共有するところだけに使います。

## AIの仕事を確かめよう

```text
この集計のバッチを、並列にして速くしてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 仕事の種類 | 待つ仕事か CPU の仕事かを見て、道具を選んだか |
| 共有するもの | スレッドで同じ変数・辞書・リストを書いていないか。書くならロックがあるか |
| 数の上限 | 相手のサーバーへ同時に送る数を絞っているか。待ち時間の上限があるか |
| 測ったか | 前と後を、何回か測って比べたか |
| 鍵の順 | 2 つ以上の鍵をとるとき、順番がそろっているか |

## レビューしよう　`A01-COMP-003-R1`

山田さんの案：`01-comp/03-concurrency/review/yamada_batch_plan.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `pools.py`・`shared.py` と測った結果を使って説明してください。
- 正しい案に直してください。

## Claudeと答え合わせしよう

```text
A01-COMP-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 待つ仕事は並行（スレッド・asyncio）で重ねる。CPU の仕事は並列（プロセス・GIL なし）で分ける
    - 並べる数を増やしても、理想どおりには速くならない。並列にできない部分とコアの違いが上限を決める
    - 共有して書くものは、競合する。共有を減らし、残りはロックで守る
    - 2 つ以上の鍵は、いつも同じ順でとる
    - 相手へ同時に送る数と、待つ時間に上限を付ける。速さは何回か測って確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `run_processes` で止まる・エラーになる | fn がモジュールの一番外で定義されているか（ラムダや中の関数は送れない） |
| 結果の順番が変わる | `ex.map` や `asyncio.gather` を使い、終わった順ではなく items の順で返しているか |
| 同時に動く数が limit を超える | `async with sem:` の中で、await しているか |
| `fetch_all` で例外が出る | `asyncio.wait_for` の `TimeoutError` を受け止めているか |
| 鍵なしでも数が合う | GIL のある Python では、たまたま合うことがある。フリースレッド版で試す |

!!! next "次のレベル"

    次の `A01-COMP-004` では、レジの通信の形式を、バイトとビットで読みます。
