---
id: A01-PROG-002
title: メモリの使われ方（集計でメモリがあふれる）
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
  - title: "Python 3.14 ドキュメント：sys（getsizeof・getrefcount）"
    url: "https://docs.python.org/3.14/library/sys.html"
  - title: "Python 3.14 ドキュメント：gc"
    url: "https://docs.python.org/3.14/library/gc.html"
  - title: "What's New In Python 3.14（ガベージコレクション）"
    url: "https://docs.python.org/3.14/whatsnew/3.14.html"
  - title: "Python 3.14 ドキュメント：データモデル（__slots__）"
    url: "https://docs.python.org/3.14/reference/datamodel.html#slots"
  - title: "Python 3.14 ドキュメント：tracemalloc"
    url: "https://docs.python.org/3.14/library/tracemalloc.html"
  - title: "Docker Docs：Resource constraints"
    url: "https://docs.docker.com/engine/containers/resource_constraints/"
---

# メモリの使われ方（集計でメモリがあふれる）

## このページでできるようになること

- 参照の数え方と GC（ガベージコレクション）で、いつメモリが空くかを説明できる
- 中までたどったメモリの大きさを測り、行の形（dict・tuple・`__slots__`）を選べる
- ジェネレータで少しずつ読み、データが増えてもメモリが増えない集計を作れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/02-memory/tools/make_log.py` | 最初からある。練習用のアクセスログ（1行に1つの JSON）を作る |
| `04-prog/02-memory/tools/load_all.py` | 最初からある。今の集計（全部を読みこんでから数える） |
| `04-prog/02-memory/tools/memwatch.py` | 最初からある。関数の時間とメモリを測る |
| `04-prog/02-memory/review/session_cache.py` | 最初からある（`A01-PROG-002-R1`で調べる） |
| `04-prog/02-memory/memsize.py` | 自分で作る（`A01-PROG-002-H1`） |
| `04-prog/02-memory/stream.py` | 自分で作る（`A01-PROG-002-H2`） |

## 案件の場面

!!! case "相談　集計のサーバーが落ちる"

    **北村CTOより：**
    アクセスログの集計が、ログの量が増えた日に止まりました。コンテナが急に終わり、エラーのメッセージもありません。

    **山田さんより：**
    会員の行動の集計は、毎日動かしていると、だんだん重くなります。でも Python にはガベージコレクションがあるので、メモリがもれることはないはずです。

## まずイメージをつかもう

!!! analogy "例えると"

    メモリは、倉庫の広さです。

    - 全部を読みこむ集計は、届いた箱を全部倉庫に積んでから数える。箱が増えると、倉庫からあふれる
    - 少しずつ読む集計は、流れてくる箱を1つずつ見て、数を板に書きとめ、箱は外へ流す。箱がいくつ来ても、倉庫は狭いまま
    - 片づけ係（参照の数え方）は、誰も使っていない箱をすぐ片づける。でも、箱どうしが互いを指していると、使っていると思って残してしまう。ときどき見回る係（GC）が、その輪を見つけて片づける

    **例えが合わないところ：** 本物の倉庫と違い、Python の「箱」には、中身の値のほかに、型や参照の数などの決まった大きさの「入れ物」の部分があります。小さな値をたくさん持つと、入れ物の部分が大きくなります。

![左では、倉庫に箱が天井まで詰まり、人が両手を上げて困っている。右では、ベルトコンベアで流れてくる箱を、人が1つずつ見て、板に書きとめている](img/memory.webp)
<p class="fig-caption">全部を積んでから数えるか、流しながら数えるか。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 変数と値 | Python の変数は、値（オブジェクト）を指す名札。代入は名札を付けかえるだけ |
| list と dict | list は順番に並べた入れもの。dict は鍵から値を引く入れもの |
| メモリの上限 | 使える量を超えると、OS やコンテナがプロセスを止める |
| ファイルを 1 行ずつ読む | `for line in f:` なら、全体を読みこまないで 1 行ずつ処理できる |
| 大きさの見積もり | 1 KiB ＝ 1,024 バイト。100 万行 × 1 行 200 バイトなら約 200 MB |

### 参照の数と GC

![参照の数が0になるとすぐ消えるふつうの場合と、MemberとVisitが互いに参照して輪になり、GCが見つけるまで残る場合と、弱い参照で輪を作らない場合を並べた図](img/mem-refs.svg)
<p class="fig-caption">参照の数が0になれば、すぐ空く。輪になった参照は、GC が見つけるまで残る。</p>

| 決まり（Python のドキュメント） | 中身 |
|---|---|
| 参照の数え方 | CPython は、ものを指している参照の数を数えている。`sys.getrefcount` の値は、引数として渡した一時的な参照の分、ふつう1つ多い |
| GC | 参照の数え方を補うもの。輪になった参照を見つけて片づける。輪を作らないと確かなら、止めてもよい |
| 世代 | GC は、何回の見回りを生きのびたかで、ものを3つの世代に分ける |
| 3.14 の GC | 3.14.0〜3.14.4 は少しずつ進める GC だったが、3.14.5 で 3.13 と同じ世代別の GC に戻った |
| `gc.collect()` | 見つけて片づけた数と、片づけられなかった数の合計を返す |

実験室の Python 3.14.11 では、`gc.get_threshold()` は `(2000, 10, 10)` でした。確保の数から解放の数を引いたものが2000を超えると、いちばん若い世代の見回りが始まります。

### 大きさを測る

| 道具 | 中身 |
|---|---|
| `sys.getsizeof(x)` | x そのものの大きさだけ。x が指している中身は数えない |
| `tracemalloc` | Python が確保したメモリのかたまりを追いかける。`get_traced_memory()` は `(今, いちばん多いとき)` |
| `ru_maxrss` | プロセス全体が使ったメモリのいちばん多いとき（OS から見た値） |
| `__slots__` | 属性を前もって決め、`__dict__` を作らせない。`__dict__` を使うより、かなり小さくなることがある |

!!! question "考えてみよう　`A01-PROG-002-Q1`"

    - `{"store": "S01", "path": "/menu", "status": 200, "ms": 42}` の `sys.getsizeof` は、中の文字や数の大きさを含みません。全部でどれだけ使っているかは、どう測ればよいでしょうか。同じ文字が何度も出てくるときは、どう数えますか。
    - 会員と訪問が互いに参照していると、集計が終わって変数を消しても、すぐにはメモリが空きません。なぜでしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>参照の数え方 | ものを指している参照の数を数え、0になったら片づけるしくみ |
| <span class="term-star">★</span>GC（ガベージコレクション） | 輪になった参照など、どこからもたどれないものを見つけて片づけるしくみ |
| <span class="term-star">★</span>ジェネレータ | `yield` で値を1つずつ渡し、次を頼まれるまで止まっている関数 |
| <span class="term-star">★</span>`__slots__` | クラスの属性を前もって決め、`__dict__` を作らせない書き方 |
| ☆弱い参照（weakref） | 参照の数に入らない参照。輪を作らずに、相手を指せる |
| ☆OOM（Out Of Memory） | メモリが足りなくなること。コンテナの上限を超えると、カーネルがプロセスを止める |

## 自分で作ろう　`A01-PROG-002-H1`

**作るファイル：** `04-prog/02-memory/memsize.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 04-prog/02-memory/memsize.py
```

<!-- design:04-prog/02-memory/memsize.py -->
| 作るもの | すること |
|---|---|
| `deep_size(obj, seen=None)` | `sys.getsizeof` を足しながら、中をたどる。`dict` はキーと値、`list`・`tuple`・`set`・`frozenset` は中身、インスタンスは `__dict__` と `__slots__` の属性。同じもの（`id` が同じ）は1回だけ数える。型・モジュール・関数はたどらない（0） |
| `Row` | `__slots__ = ("store", "path", "status", "ms")` のクラス。`Row(store, path, status, ms)`。4つが同じなら `==`。`repr` は `Row('S01', '/menu', 200, 42)` |
| `to_row(d)` | 辞書から `Row` を作る。`store` と `path` は `sys.intern` で、同じ文字を1つにする |
<!-- /design -->

```bash
python check.py A01-PROG-002-H1
```

## 自分で作ろう　`A01-PROG-002-H2`

**作るファイル：** `04-prog/02-memory/stream.py`

<!-- design:04-prog/02-memory/stream.py -->
| 作るもの | すること |
|---|---|
| `Bad` | 読めなかった行の数 `count`（最初は0）を持つ |
| `iter_rows(lines, bad=None)` | ジェネレータ。1行ずつ JSON を読み、`(store, path, ms)`（`ms` は `int`）を `yield` する。空の行は飛ばす。読めない・キーがない・数にできない行は飛ばし、`bad.count` を1増やす。先の行を読みに行かない |
| `Hist(top=5000)` | 0〜`top` の整数を、値ごとに数える（`top` より大きい値は `top` として、負は0として）。`add(v)`・`n`（数えた数）・`quantile(q)`：小さい順に `ceil(q × n)` 番目の値。空なら `ValueError` |
| `summarize(rows)` | 1回たどるだけで `({店: (件数, p95)}, Counter{道: 件数})` を返す。店は名前の順 |
| `main(path)` | ファイルを開き、`summarize(iter_rows(f, bad))` で集計して表示する（`tools/load_all.py` と同じ結果） |
<!-- /design -->

```bash
python check.py A01-PROG-002-H2
```

チェックは、20万行を流したときに、Python が使うメモリのいちばん多いときが3 MiB 未満かも見ます。

## 測ってみよう

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/04-prog/02-memory
python3 tools/make_log.py 1000000
python3 tools/memwatch.py load_all --no-trace
python3 tools/memwatch.py stream --no-trace
exit
docker run --rm --memory 300m --memory-swap 300m -v "$PWD:/work" uitho-lab \
  sh -c "cd /work/04-prog/02-memory && python3 tools/load_all.py"; echo "終了コード $?"
```

![100万行の集計で、全部読んでからは698MiB、少しずつ読むと14MiB。上限300MBのコンテナでは、全部読む版は終了コード137で止められ、少しずつ読む版は最後まで動いた](img/mem-stream.svg)
<p class="fig-caption">全部読む版は、上限を超えてカーネルに止められた。少しずつ読む版は、データの量に関係なく小さい。</p>

![100万行を持ったときのメモリ。dictは183.5MiBでいちばん大きく、__slots__のクラスは69.1MiBでいちばん小さい](img/mem-layout.svg)
<p class="fig-caption">値は同じでも、入れ物の形でメモリが変わる。</p>

| 試したこと | 結果 |
|---|---|
| 100万行を全部読んでから集計 | 1.21秒、maxrss 698 MiB |
| 少しずつ読んで集計 | 1.05秒、maxrss 14 MiB。結果は同じ |
| メモリの上限 300MB で全部読む | 「Killed」と出て終了コード137。`docker inspect` で `OOMKilled` は `true` |
| 1行の `deep_size` | dict 772バイト、`__slots__` の行 215バイト |
| tracemalloc を付けて全部読む | 7.2秒、maxrss 1809 MiB（追いかける手間で、時間もメモリも増える） |

### 輪になった参照

| 試したこと（10万件の訪問） | 結果 |
|---|---|
| 会員 ⇄ 訪問を互いに参照し、変数を消す | 81.0 MiB → 80.1 MiB。ほとんど空かない |
| そのあと `gc.collect()` | 286,533 個を見つけ、0 MiB に |
| 訪問 → 会員を弱い参照にして、変数を消す | 80.5 MiB → すぐ 0 MiB（`gc.collect()` が見つけたのは0個） |

!!! question "考えてみよう　`A01-PROG-002-Q2`"

    - p95 を出すには、ふつうは全部の値を並べ替えます。`Hist` では、なぜ全部を持たずに正しい p95 が出せるのでしょうか。どんなときには使えませんか。
    - コンテナが「エラーのメッセージもなく」終わった理由を、終了コード137から説明してください。

!!! info "現場では"

    メモリの問題は、まず「いちばん多いとき」を測ります。コンテナでは上限を決めて、超えたら止まる前提で作ります。止まったときは `docker inspect` の `OOMKilled` や、カーネルのログで確かめます。
    大きなデータは、ジェネレータやファイルを1行ずつ読むなど、流しながら処理します。並べ替えや結合のように全部が要る処理は、データベースや、分けて処理するしくみに任せます。

## AIの仕事を確かめよう

```text
1億行のアクセスログから、店ごとの p95 を出す Python のコードを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 全部をリストにしていないか | `readlines()` や `[json.loads(x) for x in f]` がないか |
| p95 の出し方 | 全部の値を持っていないか。持つなら、どれだけのメモリになるかを見積もる |
| 実際に | `tools/memwatch.py` のように、`ru_maxrss` を測る。上限つきのコンテナで動かす |

## レビューしよう　`A01-PROG-002-R1`

山田さんのコード：`04-prog/02-memory/review/session_cache.py`（先頭に、山田さんのメモがある）

- メモの3つの考えと、コードの問題を、測った値（`tracemalloc`・`deep_size`・時間）で説明してください。
- メモリが増えず、速く動くように直してください。

## Claudeと答え合わせしよう

```text
A01-PROG-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 参照の数が0になれば、すぐ空く。輪になった参照は、GC が見つけるまで残る
    - GC があっても、参照を持ち続ければメモリは増え続ける（もれる）
    - `sys.getsizeof` は中身を数えない。中までたどり、同じものは1回だけ数える
    - 大きなデータは流しながら処理する。必要なものだけ、小さな形で持つ

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `deep_size` が止まらない | 見たものの `id` を覚え、2回目は0にしているか |
| `__slots__` の属性が数えられない | `__dict__` がないので、`type(obj).__mro__` の各クラスの `__slots__` を見る |
| ジェネレータのはずなのに、メモリが増える | 途中で `list()` にしていないか。値をためる辞書が大きくなっていないか |
| tracemalloc の値と maxrss が違う | tracemalloc は Python が確保したものだけ。maxrss はプロセス全体で、OS に返していない分も含む |
| 上限つきのコンテナで、エラーなしに終わる | 終了コード137と `OOMKilled` を確かめる |

!!! next "次のレベル"

    次のレッスンでは、データ構造を自分で作ります。ハッシュ表・ヒープ・木を作り、検索の速さと衝突を測ります。
