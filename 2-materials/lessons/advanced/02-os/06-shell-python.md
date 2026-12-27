---
id: A01-OS-006
title: シェルからPythonへ（JSONのログを大量に調べる）
level: 上級
area: OSとLinux
required: false
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  docker: "29"
  jq: "1.7"
sources:
  - title: "jq 1.7 Manual"
    url: "https://jqlang.org/manual/v1.7/"
  - title: "Linux man-pages：xargs(1)"
    url: "https://man7.org/linux/man-pages/man1/xargs.1.html"
  - title: "Linux man-pages：find(1)"
    url: "https://man7.org/linux/man-pages/man1/find.1.html"
  - title: "Python：subprocess（Security Considerations）"
    url: "https://docs.python.org/3/library/subprocess.html"
  - title: "Python：shlex"
    url: "https://docs.python.org/3/library/shlex.html"
---

# シェルからPythonへ（JSONのログを大量に調べる）

## このページでできるようになること

- jq・sort・xargs で JSON Lines のログを調べ、壊れた行や空白の入ったファイル名でも正しく動く書き方ができる
- 同じ調べものを Python でも書き、答えと時間を比べて、どこで Python に移すかを判断できる
- シェルの道具を Python から、シェルを通さずに安全に動かせる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `02-os/06-shell-python/tools/make_logs.py` | 最初からある。42 店のアクセスログ（42 万行）を `out/logs/` に作る |
| `02-os/06-shell-python/tools/bench.py` | 最初からある。シェルと、自分の `logq.py`・`runner.py` で、同じ調べものをして比べる |
| `02-os/06-shell-python/review/yamada_oneliners.sh` | 最初からある。山田さんの調べ方（`A01-OS-006-R1`で調べる） |
| `02-os/06-shell-python/logq.py` | 自分で作る（`A01-OS-006-H1`） |
| `02-os/06-shell-python/runner.py` | 自分で作る（`A01-OS-006-H2`） |

前のレッスンまでで、Linux の上で仕事を動かし、守る方法を学びました。この任意のレッスンでは、その仕事が残したログを調べる道具を選びます。

## 案件の場面

!!! case "相談　朝のエラーの数が合わない"

    **鈴木さん（データ）より：**
    毎朝、山田さんがログからエラーを数えています。でも、私が Python で数えると、倍くらい違います。

    **山田さんより：**
    シェルの一行で十分です。速いし（`review/yamada_oneliners.sh`）。

    **黒田さん（DB）より：**
    速くても、答えが違えば意味がありません。どこで答えが変わるのか、まず測りましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    紙の帯を仕分ける作業場です。

    - 小さな道具を管でつなぐと、帯がどんどん流れて速い（パイプ）
    - でも、破れた帯が来ると道具が止まり、帯の途中のすき間で切れてしまう（壊れた行・空白の入った名前）
    - 作業台の人は少しゆっくりだが、破れた帯を脇によけて数え、あとで報告できる（Python）

    **例えが合わないところ：** 実際には、管の道具でも「破れた帯をよける」書き方ができます。知っていれば、シェルでも正しく速く数えられます。

![左では管でつないだ小さな道具が紙の帯を次々に渡すが、破れた帯で詰まる。右では作業台の人が同じ帯を落ち着いて仕分ける](img/shell-python.webp)
<p class="fig-caption">速さより先に、答えが正しいか。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| JSON Lines | 1 行に 1 つの JSON。ログによく使う |
| パイプ（<code>&#124;</code>） | 前の命令の出力を、次の命令の入力にする |
| <code>sort &#124; uniq -c</code> | 並べて、同じ行を数える |
| `xargs` | 入力を引数に変えて命令を動かす |
| 単語の分割 | シェルは、引用していない `$(…)` の結果を空白で切る |

### 道具の決まり（公式の説明より）

| 道具 | 決まり |
|---|---|
| `jq -R` | 入力を JSON として読まず、1 行ずつ文字列として渡す |
| `fromjson` | 文字列を JSON として読む |
| `EXP?` | `try EXP` の短い書き方。誤りを出さずに飛ばす |
| `xargs` | 入力は空白か改行で区切られる。空白の入ったファイル名は正しく扱えない |
| `xargs -0` と `find -print0` | 区切りを NUL にする。`-P` で同時に動かす数を決める（決めなければ 1） |
| `subprocess`（`shell=True` なし） | シェルを通さない。`shell=True` なら、引用はアプリの責任になる |
| `shlex.join` | 引数のリストを、シェル用に安全に引用した 1 行にする |

!!! question "考えてみよう　`A01-OS-006-Q1`"

    - `grep '"level":"error"'` で数えると、どんな行を数えそこねると思いますか。
    - `for f in $(ls out/logs)` は、`store 41 (old).jsonl` というファイルをどう扱うと思いますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>JSON Lines | 1 行に 1 つの JSON を書いたファイル。行ごとに読める |
| <span class="term-star">★</span>NUL 区切り | ファイル名に入らない文字（NUL）で区切ること。`-print0` と `-0` |
| ☆百分位（nearest-rank） | 小さい順に並べた ceil(q/100 × n) 番目の値 |
| ☆シェルインジェクション | 引用されていない値が、シェルの命令として読まれてしまうこと |

## 実験の準備

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 02-os/06-shell-python/tools/make_logs.py
```

## 自分で作ろう　`A01-OS-006-H1`

**作るファイル：** `02-os/06-shell-python/logq.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:02-os/06-shell-python/logq.py -->
| 作るもの | すること |
|---|---|
| `read_records(paths)` | (記録のリスト, 読めなかった行の数)。空の行は数えない |
| `count_by(records, key, where=None)` | where に合う記録を、key の値ごとに数える（`Counter`） |
| `percentile(values, q)` | nearest-rank の百分位。空なら None |
| `percentile_by(records, group_key, value_key, q=95)` | グループごとの百分位（キーの順） |
| `top_n(counter, n)` | 多い順、同じ数ならキーの小さい順 |
<!-- /design -->

```bash
python check.py A01-OS-006-H1
```

## 自分で作ろう　`A01-OS-006-H2`

**作るファイル：** `02-os/06-shell-python/runner.py`（標準ライブラリだけ。jq を使う）

<!-- design:02-os/06-shell-python/runner.py -->
| 作るもの | すること |
|---|---|
| `find_files(root, suffix=".jsonl")` | 下のフォルダもふくめ、名前の順に。空白やかっこが入っていてもよい |
| `jq_lines(filter_, paths)` | <code>["jq", "-R", "-r", "fromjson? &#124; …", *paths]</code> を、シェルを通さずに動かす |
| `parallel_map(fn, items, workers=4)` | 同時に workers 個まで。結果は items の順 |
| `shell_quote(args)` | `shlex.join` で、人に見せる 1 行を作る |
| `audit(script)` | `(行, コード)`：`ls-loop`・`xargs-no-null`・`grep-json`・`jq-strict`・`unquoted-var` |
<!-- /design -->

```bash
python check.py A01-OS-006-H2
docker run --rm -v "$PWD/02-os/06-shell-python:/work" uitho-lab python3 /work/tools/bench.py
```

## 測ってみよう

実験室（`uitho-lab`、CPU 2 個）で、42 ファイル・42 万行を調べました。

![grepは5083件、そのままのjqは途中で止まり、壊れた行を飛ばすjqとPythonは9562件で一致した](img/shpy-count.svg)
<p class="fig-caption">速い一行が、半分しか数えていなかった。</p>

- `grep '"level":"error"'` は 5,083 件。3 割ほどのファイルは `"level": "error"` と空白の入った書き方で、それを数えていない
- そのままの `jq` は、途中で切れた行に当たって止まった（2 件を出したところで、読む誤りになった）
- `jq -R 'fromjson? | …'` と Python は、どちらも 9,562 件で一致した。Python は、読めない行が 445 行あったことも報告できた
- エラーの多い店は、どちらも店 7（930 件）・店 23（823 件）・店 37（223 件）

![空白とかっこのある名前は、ls の結果では3つに切れる。find -print0 と xargs -0 は NUL で区切るので切れない](img/shpy-names.svg)
<p class="fig-caption">名前に空白があると、シェルの「ふつう」が壊れる。</p>

![1つの条件で数えるのはどちらでもよい。百分位や壊れた行の報告はPythonが向く。ファイルを同時に動かすのは、どちらも2倍ほど速くなった](img/shpy-decide.svg)
<p class="fig-caption">簡単な集計はシェルで十分。計算が複雑になったら Python へ。</p>

- 道ごとの 95% の応答時間は、シェル（jq・sort・awk）でも Python でも同じ値になった。ただ、シェルは 5.31 秒、Python は読むのに 0.44 秒・計算に 0.05 秒
- シェルの書き方は、awk の中で配列を作り、順位を計算する長い一行になった。Python は `percentile_by` の 1 回の呼び出し
- ファイルごとに同時に動かすと、xargs -P 2 も Python のスレッド 2 本も、0.49 秒から 0.26 秒になった。CPU が 2 個なので、4 にしても速くならない

!!! question "考えてみよう　`A01-OS-006-Q2`"

    - 調べものを、シェルの一行のままにするか、Python に移すかを決めるとき、どんな基準を使いますか。3 つ挙げてください。
    - Python から `subprocess.run(f"jq '{filt}' {path}", shell=True)` と書くと、何が危ないですか。

!!! info "現場では"

    その場で一度だけ調べるなら、シェルの一行が速くて便利です。毎朝くり返す・人に渡す・答えが報告に載るなら、テストのできる Python に移します。
    どちらでも、壊れた行の数と、読んだファイルの数を一緒に出します。「何件読めなかったか」が分からない数字は、信じられません。

## AIの仕事を確かめよう

```text
このログフォルダから、店ごとのエラーの数を数える一行のコマンドを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 書き方のゆれ | grep で JSON を探していないか。jq で項目として読んでいるか |
| 壊れた行 | <code>jq -R 'fromjson? &#124; …'</code> のように、壊れた行で止まらないか。何行飛ばしたか分かるか |
| ファイル名 | `$(ls)` を使っていないか。<code>find -print0 &#124; xargs -0</code> か |
| 確かめた跡 | 別の方法（Python など）で数えた答えと比べたか |

## レビューしよう　`A01-OS-006-R1`

山田さんの調べ方：`02-os/06-shell-python/review/yamada_oneliners.sh`

- 5 つの命令のそれぞれで、何が問題かを、自分の `audit()` と `bench.py` の結果で説明してください。
- 直した命令と、Python に移すべきものを書いてください。

## Claudeと答え合わせしよう

```text
A01-OS-006-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - JSON は grep ではなく、項目として読む（jq・Python）
    - 壊れた行で止まらず、飛ばした数を報告する
    - ファイル名は NUL で区切る（`find -print0 | xargs -0`）。`$(ls)` で回さない
    - 計算が複雑になる・くり返す・人に渡すなら、Python に移してテストする
    - Python からシェルの道具を使うときは、リストで渡し、`shell=True` を使わない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| jq が途中で止まる | `-R` と `fromjson?` を使ったか |
| 百分位がシェルと Python で合わない | どちらも nearest-rank か。並べるとき、数として並べたか（`sort -g`） |
| `jq_lines` が「No such file」 | パスをリストの 1 つの要素として渡したか。文字列をつないでいないか |
| 同時に動かしても速くならない | CPU の数を見たか（`nproc`） |

!!! next "次のレベル"

    これで 02 章は終わりです。次の 03 章では、ネットワークを観察します。
