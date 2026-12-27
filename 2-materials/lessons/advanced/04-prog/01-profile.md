---
id: A01-PROG-001
title: プロファイリング（どこが遅いか分からない）
level: 上級
area: プログラミング
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  docker: "29"
sources:
  - title: "Python 3.14 ドキュメント：The Python Profilers"
    url: "https://docs.python.org/3.14/library/profile.html"
  - title: "Python 3.15 ドキュメント：profiling.sampling（Tachyon）"
    url: "https://docs.python.org/3.15/library/profiling.sampling.html"
  - title: "PEP 799：A dedicated profiling package for organizing Python profiling tools"
    url: "https://peps.python.org/pep-0799/"
  - title: "Python ドキュメント：signal"
    url: "https://docs.python.org/3/library/signal.html"
  - title: "Brendan Gregg：Flame Graphs"
    url: "https://www.brendangregg.com/flamegraphs.html"
---

# プロファイリング（どこが遅いか分からない）

## このページでできるようになること

- 決定的なプロファイラ（cProfile）とサンプリングのプロファイラの違いを、しくみから説明できる
- シグナルを使ったサンプリングのプロファイラと、フレームグラフを自分で作れる
- 測った結果からいちばん重いところを見つけ、正しく測って速さを比べられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/01-profile/tools/make_orders.py` | 最初からある。練習用の注文のデータを作る |
| `04-prog/01-profile/tools/report.py` | 最初からある。店ごと・日ごとの売上の集計（遅い） |
| `04-prog/01-profile/review/yamada_fast.py` | 最初からある（`A01-PROG-001-R1`で調べる） |
| `04-prog/01-profile/sampler.py` | 自分で作る（`A01-PROG-001-H1`） |
| `04-prog/01-profile/flame.py` | 自分で作る（`A01-PROG-001-H2`） |

## 案件の場面

!!! case "相談　毎晩の集計が遅い"

    **北村CTOより：**
    毎晩の売上の集計が、店が増えるたびに遅くなっています。どこが遅いのか、誰にも分かりません。

    **山田さんより：**
    cProfile で見て、呼び出しの多い関数を速くしました。3倍速くなりました！

## まずイメージをつかもう

!!! analogy "例えると"

    台所のどこで時間がかかっているかを調べる2つのやり方です。

    - 決定的（cProfile）：料理人が作業を始めるたび・終えるたびに、ストップウォッチを押して書きとめる。正確だが、書きとめる手間で料理が遅くなる
    - サンプリング：店長が1秒ごとに写真を撮る。あとで写真を並べると、いちばん多く写っている作業が、いちばん時間を使っている作業
    - 写真に何度も写るのは、箱の山から食材を探している人だった

    **例えが合わないところ：** 写真は撮るだけですが、プログラムでは「今どの関数の中か」をのぞく手間も少しかかります。また、ごく短い作業は、写真に写らないこともあります。

![左に箱の山がある。台所で3人の料理人が働き、その横で人がカメラで写真を撮っている。右の板には、撮った写真が並んでいる](img/profile.webp)
<p class="fig-caption">ときどき写真を撮って並べると、どこで時間を使っているかが見える。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 関数の呼び出し | 関数は別の関数を呼び、呼ばれた側が終わると戻る。この重なりが呼び出しの積み重ね（スタック） |
| time.perf_counter | 短い時間を測る時計。前後で読んで引き算する |
| シグナル | OS がプロセスに送る知らせ。決まった間隔でタイマーの知らせを受け取れる |
| くり返して測る | 1 回だけだと、ほかの仕事の影響を受けて値がぶれる。何回か測って中央値を見る |
| 推測より計測 | 遅いところは、思いこみと違う場所にあることが多い |

### 2つの測り方

![cProfileは関数の出入りのたびに記録し、サンプリングは決まった間隔で呼び出しの積み重ねをのぞいて数えることを、同じ処理の時間の線で比べた図](img/prof-ways.svg)
<p class="fig-caption">全部を記録するか、ときどきのぞくか。</p>

| 種類 | しくみ | 出るもの |
|---|---|---|
| 決定的（cProfile） | 関数の呼び出し・戻り・例外のたびに記録する | `ncalls`（回数）・`tottime`（中の関数の時間を除いた、その関数だけの時間）・`cumtime`（中の関数も含めた時間） |
| サンプリング | 決まった間隔で、今の呼び出しの積み重ねを記録する | 積み重ねごとの回数。時間は、回数から見積もった値 |

- Python のドキュメントは、プロファイラは実行の様子を知るためのもので、速さを比べる（ベンチマーク）ためのものではない、としています。速さは `timeit` などで測ります
- Python 3.15 では、サンプリングのプロファイラ Tachyon（`profiling.sampling`）が標準で入りました。動いているプロセスにも、つなげられます。この教材の実験室は 3.14 なので、同じ考え方のものを自分で作ります

### シグナルでのぞく

| 決まり（Python の `signal`） | 中身 |
|---|---|
| `setitimer(ITIMER_PROF, 間隔, 間隔)` | プロセスが動いている時間（システムが代わりに動く時間も含む）で数え、間隔ごとに `SIGPROF` を送る |
| Python のシグナルハンドラ | C の低いレベルのハンドラの中では動かない。印を付けておき、あとで（たとえば次のバイトコードの命令で）動く |
| どのスレッドで | メインスレッドで動く |
| ハンドラの引数 | `(シグナルの番号, 今のフレーム)`。フレームの `f_back` をたどると、呼び出し元が分かる |

### フレームグラフ

Brendan Gregg のフレームグラフでは、1つの四角が1つの関数の呼び出しです。縦は積み重ねの深さ（下が外側）、横幅は積み重ねに現れた回数の多さです。横の並びは名前の順で、時間の流れではありません。元になるのは、`main;build;find_item 6` のように、関数をセミコロンでつなぎ、空白と回数を書いた「たたんだ積み重ね」です。

!!! question "考えてみよう　`A01-PROG-001-Q1`"

    - cProfile で見ると、小さな関数をたくさん呼ぶところが、実際より重く見えることがあります。なぜでしょうか。
    - サンプリングで、1回に0.1ミリ秒しかかからない関数を、1ミリ秒ごとにのぞいたら、どう見えるでしょうか。何万回も呼ばれる場合と、1回だけの場合で考えてください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>プロファイラ | プログラムのどこで時間を使っているかを測る道具 |
| <span class="term-star">★</span>決定的なプロファイリング | 関数の出入りを全部記録して測ること（cProfile） |
| <span class="term-star">★</span>サンプリング | 決まった間隔で、今どこを動いているかをのぞいて数えること |
| <span class="term-star">★</span>フレームグラフ | 呼び出しの積み重ねを、四角の幅で回数の多さを表して並べた図 |
| ☆tottime・cumtime | その関数だけの時間 / 中の関数も含めた時間 |
| ☆ホットスポット | 時間の多くを使っている、限られた場所 |

## 自分で作ろう　`A01-PROG-001-H1`

**作るファイル：** `04-prog/01-profile/sampler.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 04-prog/01-profile/sampler.py
```

<!-- design:04-prog/01-profile/sampler.py -->
| 作るもの | すること |
|---|---|
| `frame_name(frame)` | 関数の名前。`frame.f_code.co_qualname`（`Shop.where` のように、クラスの名前も入る） |
| `stack_of(frame, stop)` | `frame` から `f_back` をたどり、`stop` のフレームの手前まで。外側から順の名前のタプル |
| `sample(fn, *args, interval=0.001, **kwargs)` | `SIGPROF` のハンドラを付け、`ITIMER_PROF` で `interval` 秒ごとに `stack_of` を数えながら `fn` を動かす。`(fn の戻り値, Counter)` を返す。積み重ねは `fn` から始め、`sample` 自身は入れない。例外が起きても、タイマーを止め、ハンドラを元に戻す |
| `fold(counts)` | たたんだ積み重ねの行（`a;b;c 回数`）を、積み重ねの順に並べて改行でつなぐ |
| `self_total(counts)` | `{名前: (自分の回数, 中も含めた回数)}`。自分＝積み重ねの最後。再帰で同じ名前が2回あっても、1つのサンプルで1回と数える |
| `top(counts, n=10)` | 自分の回数の多い順（同じなら中も含めた回数、名前の順）に `(名前, 自分の割合, 中も含めた割合)` |
<!-- /design -->

```bash
python check.py A01-PROG-001-H1
```

## 自分で作ろう　`A01-PROG-001-H2`

**作るファイル：** `04-prog/01-profile/flame.py`

<!-- design:04-prog/01-profile/flame.py -->
| 作るもの | すること |
|---|---|
| `parse_folded(text)` | たたんだ積み重ねを `Counter{タプル: 回数}` に。最後の空白で分け、同じ積み重ねは足す。空の行は飛ばし、回数のない行は `ValueError` |
| `layout(counts)` | 四角のリスト `{"name", "depth", "x", "width"}`。同じ深さで同じ名前の続きはまとめ、子は名前の順に左から並べる。`x`・`width` はサンプルの数 |
| `to_svg(rects, width=1000, row=18)` | SVG の文字列。四角ごとに `<rect>` と、名前・回数・割合の `<title>`。高さは「深さ×`row`」、下が深さ0。名前は HTML のエスケープをする |
<!-- /design -->

```bash
python check.py A01-PROG-001-H2
```

## 測ってみよう

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/04-prog/01-profile
python3 tools/make_orders.py 200000
python3 -m cProfile -s tottime tools/report.py | head -20
python3 - <<'PY'
import sys; sys.path.insert(0, "tools")
import report, sampler, flame
_, c = sampler.sample(report.main)
for row in sampler.top(c, 6): print(row)
open("out/report.svg", "w").write(flame.to_svg(flame.layout(c)))
PY
```

`out/report.svg` をブラウザで開くと、四角にマウスを乗せて回数を見られます。

![cProfileではfind_itemが41%、サンプリングでは64%に見えた。かかった時間は、そのまま1.74秒、cProfile2.82秒、サンプリング1.75秒](img/prof-compare.svg)
<p class="fig-caption">cProfile は記録の手間で1.6倍遅くなり、小さな関数をたくさん呼ぶ部分が重めに見えた。</p>

![自作のプロファイラで取ったフレームグラフ。buildの上に、find_item（66%）とparse_day（27%）が乗っている](img/prof-flame.svg)
<p class="fig-caption">いちばん幅の広い find_item が、いちばん時間を使っている。</p>

| 試したこと（20万行） | 結果 |
|---|---|
| そのまま | 1.74秒 |
| cProfile | 2.82秒（関数の呼び出しを640万回記録）。find_item 41%・strptime の中 26%・money 4% |
| 自作のサンプリング（1ミリ秒） | 1.75秒（約1750回のぞいた）。find_item 64%・strptime の中 22% |
| サンプリングを3回 | find_item は 64%・66%・65%。1回ごとに少しずつ違う |
| サンプリング（10ミリ秒） | 174回。find_item 64% |

- find_item は、800品のリストを前から順に探していました。1行ごとに平均400回比べるので、20万行で約8000万回です
- サンプリングは、ほとんど遅くなりませんでした。でも値は回数からの見積もりで、回ごとにぶれます

!!! question "考えてみよう　`A01-PROG-001-Q2`"

    - find_item をどう直しますか。直したあと、どう測って「速くなった」と言いますか。
    - サンプリングの間隔を短くすると、何がよくなり、何が悪くなりますか。

!!! info "現場では"

    動いている本番のプロセスには、外からのぞくサンプリングのプロファイラ（py-spy や、Python 3.15 の Tachyon）を使います。止めたり書きかえたりせずに測れます。決定的なプロファイラは、回数も知りたいときに、手元で使います。
    直すのは、測っていちばん重いところから。速くなったかは、同じデータ・同じ範囲を、何回か測って比べます。

## AIの仕事を確かめよう

```text
この集計のプログラムを速くしてください。（tools/report.py を貼る）
```

| 確かめること | どう確かめるか |
|---|---|
| 測ってから直しているか | 直す前にプロファイラの結果を示し、いちばん重いところを直しているか |
| 結果が同じか | 元の `build` の結果と `==` で比べる |
| 本当に速いか | 同じデータで、`build` だけを何回か測り、最短か真ん中の値で比べる |
| 実際に | 自作の `sampler` で、直したあとに何が重いかを見る |

## レビューしよう　`A01-PROG-001-R1`

山田さんの版：`04-prog/01-profile/review/yamada_fast.py`（ファイルの先頭に、山田さんのメモがある）

- 山田さんの直し方と、速さの測り方の問題を、自分の `sampler` と測った値で説明してください。
- 正しく直して、元の `build` と結果が同じこと、何倍速くなったかを示してください。

## Claudeと答え合わせしよう

```text
A01-PROG-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 推測で直さず、測っていちばん重いところから直す
    - cProfile は回数と時間が細かく出るが、記録の手間で見え方がゆがむ。サンプリングは軽いが、回数からの見積もり
    - サンプリングは、シグナルで今の呼び出しの積み重ねをのぞき、数えるだけ。フレームグラフは、その回数を幅で表す
    - 速さは、同じデータ・同じ範囲を、何回か測って比べる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| サンプルが1つも取れない | `ITIMER_PROF` は CPU を使った時間で数える。`time.sleep` で待つだけの処理では数えない |
| `sample` 自身が積み重ねに入る | たどるのを、`sample` のフレームの手前で止める（`sys._getframe()` で自分のフレームを取っておく） |
| 終わったあとも `SIGPROF` が来る | `finally` でタイマーを0にし、ハンドラを元に戻す |
| スレッドの中で `signal.signal` がエラー | ハンドラはメインスレッドでしか付けられない |
| フレームグラフの四角がずれる | 子の `x` は親の `x` から始め、子を置くたびに幅を足す |

!!! next "次のレベル"

    次のレッスンでは、時間ではなくメモリの使われ方を測ります。参照の数え方と GC、ジェネレータで、集計がメモリからあふれないようにします。
