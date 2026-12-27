---
id: A01-PROG-008
title: 設計の原則と層（変更のたびに全部壊れる）
level: 上級
area: プログラミング
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
sources:
  - title: "Python 3.14 ドキュメント：ast"
    url: "https://docs.python.org/3.14/library/ast.html"
  - title: "Python 3.14 ドキュメント：typing（Protocol）"
    url: "https://docs.python.org/3.14/library/typing.html#typing.Protocol"
  - title: "Python 3.14 ドキュメント：インポートシステム"
    url: "https://docs.python.org/3.14/reference/import.html"
---

# 設計の原則と層（変更のたびに全部壊れる）

## このページでできるようになること

- 依存の向き・層・循環を、import のグラフとして調べる道具を作れる
- 決まり（計算）を外のもの（データベース・時刻・メール）から切りはなし、口（Protocol）を通してつなぎ直せる
- 層の決まりを、テストとして毎回確かめられる（境界を守るテスト）

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/08-design/tangled/` | 最初からある。絡み合ったカフェの注文システム（`__init__.py` に決まりが書いてある） |
| `04-prog/08-design/review/yamada_cafe/`・`review/check_layers_yamada.py` | 最初からある（`A01-PROG-008-R1`で調べる） |
| `04-prog/08-design/tools/inspect_deps.py` | 最初からある。あなたの deps.py で依存を調べる |
| `04-prog/08-design/tools/scenario.py` | 最初からある。同じ注文の流れを、tangled とあなたの cafe で動かして比べる |
| `04-prog/08-design/deps.py` | 自分で作る（`A01-PROG-008-H1`） |
| `04-prog/08-design/cafe/` | 自分で作る（`A01-PROG-008-H2`） |

## 案件の場面

!!! case "相談　メールを変えたら、計算のテストが落ちた"

    **北村CTOより：**
    注文のメールを、ファイルへの記録から本物のメールのサービスに変えようとしたら、料金の計算のテストまで落ちました。WELCOME クーポンを直したときも、データベースのモジュールまで触ることになりました。どこを変えても全部に響きます。

    **山田さんより：**
    別の店のシステムは、もう層に分けました。自分で作ったチェックで確かめて、層の違反は0件です。

## まずイメージをつかもう

!!! analogy "例えると"

    カフェの機械と、壁のコンセントです。

    - 機械を壁に直接つなぐと、1台を取りかえるだけで、ほかの機械のコードまで引っぱられる（絡み合った依存）
    - 壁に決まった形のコンセント（口）があれば、形に合うプラグの機械なら、どれでも差しかえられる（口に合わせて作った部品）
    - 機械はコンセントの形だけを知っていればよく、電気がどこの発電所から来るかは知らなくてよい（決まりは外のものを知らない）

    **例えが合わないところ：** プログラムでは、口の形（メソッドの名前と引数）を自分たちで決めます。口を作りすぎると、読む人が追いかけにくくなります。

![左の機械はコードが絡み合い、トースターを動かすと、ほかの機械まで引っぱられる。右の機械はそれぞれ壁のコンセントにつながり、店員も笑顔でトースターを差しかえている](img/design.webp)
<p class="fig-caption">直接つなぐと、1台の交換が全部に響く。口があれば、差しかえは1か所で済む。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| モジュールと import | 1 つの .py が 1 つのモジュール。import で、ほかのモジュールを使う |
| 関数の引数 | 外から渡せば、中身を差しかえられる。時刻を引数で受け取れば、テストの時刻は自由に決められる |
| グラフ | 点と矢印の集まり。輪になっていれば、どこから読んでも終わらない |
| 責任 | 1 つの部品に、1 つの理由で変わる仕事だけを持たせる |
| Protocol | 「このメソッドがあれば合う」という型 |

### 依存の向き

A が B を import すると、B を変えたときに A が影響を受けるかもしれません。だから、**変わりにくいもの**（店の決まり）に向かって依存し、**変わりやすいもの**（データベース・メールのサービス・画面）から依存されないようにします。

![絡み合った版ではdb・models・pricingが輪になってお互いをimportし、作り直した版ではmainから決まりの部品まで矢印がすべて一方向に並ぶ様子を比べた図](img/design-graph.svg)
<p class="fig-caption">輪（循環）があると、輪の中のどれを変えても、輪の全部が影響を受ける。</p>

| 言葉 | この教材での意味 |
|---|---|
| 影響を受けうる部品 | ある部品を、直接・間接に import している部品（import の矢印を逆にたどる） |
| 不安定さ I | 使う数 ÷（使われる数＋使う数）。0 は「使われるだけ」（変えにくいので、変わりにくい決まりを置く）。1 は「使うだけ」（組み立ての場所など） |
| 循環 | お互いにたどり着ける部品の集まり。Python では読む順番によって `ImportError`（partially initialized module）になる |
| 関数の中の import | 呼んだときに読む。ファイルの先頭だけを見ても気づかない、隠れた依存になる |

### 依存を逆にする

![決まりを中心に、口・手順・本物の部品を外側に重ね、importが外から内へだけ向く様子と、手順が本物を直接使う形から口を通して使う形への変化を表した図](img/design-inward.svg)
<p class="fig-caption">手順は「口」だけを知る。本物の部品が口に合わせるので、矢印の向きが逆になる。</p>

- **domain**（決まり）：計算だけ。データベース・時刻・メールを import しない。時刻や「初めての注文か」は引数で受け取る
- **ports**（口）：`typing.Protocol` で、必要なメソッドの形だけを決める。Protocol は、名前を継承しなくても、形が合えば当てはまる（構造的な型）
- **service**（手順）：口を通して受け取った部品を使い、決まりを呼ぶ
- **adapters・main**：本物の部品と、それらをつないで手順を作る場所（組み立てる場所）

!!! question "考えてみよう　`A01-PROG-008-Q1`"

    - tangled で「メールを本物のサービスに変える」とき、影響を受けうるモジュールはどれでしょうか。グラフの矢印を逆にたどって答えてください。
    - 決まり（domain）を「何も import せず、みんなから使われる」場所にするのは、なぜでしょうか。不安定さ I の言葉で説明してください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>依存の向き | どの部品がどの部品を使う（import する）か。変わりにくいものへ向ける |
| <span class="term-star">★</span>層 | 部品を役目ごとにまとめ、上から下へだけ使ってよいとする決まり |
| <span class="term-star">★</span>依存性の逆転 | 手順が本物を直接使わず、口（抽象）を使い、本物が口に合わせること |
| ☆循環 import | モジュールどうしがお互いを import していること |
| ☆組み立てる場所 | 本物の部品をつないで、使える形にする1か所（ここでは `main`） |
| ☆境界を守るテスト | 層や依存の決まりが守られているかを、毎回のテストで確かめること |

## 自分で作ろう　`A01-PROG-008-H1`

**作るファイル：** `04-prog/08-design/deps.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 04-prog/08-design/deps.py
```

<!-- design:04-prog/08-design/deps.py -->
| 作るもの | すること |
|---|---|
| `Edge(src, dst, line, lazy)` | import 1本。`lazy` は関数の中の import か（`frozen=True` の dataclass） |
| `Graph(modules, edges)` | `deps(m)` で、m が import するモジュールの集合 |
| `scan(root, package)` | `root/package` の .py を `ast` で読む。モジュール名は `package.a.b`（`__init__.py` はフォルダの名前）。ファイルのどこにある import も数え、パッケージの中どうしだけを残す。相対 import（`from ..x import y`）を解決する。`from p.a import b` は、`p.a.b` がモジュールならそれ、違えば `p.a`。ないモジュールは、あるところまで親をたどる。自分自身は数えない。同じ（src, dst, 行）は1本 |
| `cycles(g)` | 2つ以上がお互いにたどり着ける集まり（強連結成分）。それぞれ名前順、全体も名前順 |
| `check_layers(g, layers)` | layers は上から下の順。モジュールは、いちばん長く一致する層に入る。下の層から上の層への Edge を返す。どの層にも入らないものは見ない |
| `impact(g, module)`・`metrics(g)` | 直接・間接に module を import するものの集合。モジュールごとの（使われる数, 使う数, I）。I は小数第3位まで、どちらも0なら0.0 |
<!-- /design -->

```bash
python check.py A01-PROG-008-H1
```

## 自分で作ろう　`A01-PROG-008-H2`

**作るフォルダ：** `04-prog/08-design/cafe/`。tangled と同じ決まりで動くように作り直します。

<!-- design:04-prog/08-design/cafe/ -->
| ファイル | 作るもの |
|---|---|
| `__init__.py` | 空でよい |
| `domain.py` | `MENU`、`Member(id, name, rank, email)`・`Bill(subtotal, discount, total)`（`frozen=True`）、`price(items, rank, coupon=None, *, hour, first_order)`、`receipt_mail(member, total)`。cafe のほかの部品も、外のもの（sqlite3・os・pathlib）も import しない |
| `ports.py` | Protocol の `Store`（`get_member`・`count_orders`・`add_order(member_id, total, at)`・`sales_on(day)`）、`Mailer`（`send(to, body)`）、`Clock`（`now()`） |
| `service.py` | `OrderService(store, mailer, clock)`。`place(member_id, items, coupon=None)` は控えの dict を返す。いない会員は `KeyError`。まちがいのときは記録もメールもしない。`sales(day)`。domain と ports だけを import する |
| `adapters.py` | `SqliteStore(conn)`（表を作る。`add_member(member)` もある）、`FileMailer(path)`（1行に `宛先\t本文`）、`SystemClock` |
| `main.py` | `build(db_path, mail_log)` が `(OrderService, SqliteStore)` を返す（組み立てる場所） |
<!-- /design -->

```bash
python check.py A01-PROG-008-H2
```

## 測ってみよう

```bash
cd 04-prog/08-design      # 1-workspace で、作業フォルダの .venv を使う
python tools/scenario.py
python tools/inspect_deps.py . tangled
python tools/inspect_deps.py . cafe cafe.main cafe.adapters cafe.service cafe.ports cafe.domain
```

| 試したこと | 結果 |
|---|---|
| `scenario.py`（10の注文と2日の売上） | 控え・まちがい・売上（2,852円と830円）・メール4通が、すべて同じ |
| tangled の依存 | モジュール5つ（`__init__.py` を除く）・import 8本。db → models → pricing → db の循環。db を変えると、ほかの4つ全部が影響を受けうる |
| cafe の依存 | モジュール5つ（同じ）・import 6本。循環なし。adapters を変えて影響を受けうるのは main だけ |
| tangled を試すのに要ること | 環境変数でデータベースの場所を変える・作業フォルダを移す・2つのモジュールの `datetime` を差しかえる |
| db の `datetime` だけ差しかえ忘れると | 注文は今日の日付で記録され、12月23日の売上は0円になる（テストが静かにまちがう） |

![データベースの部品を変えたときの影響は、絡み合った版で4つ、作り直した版で1つ。テスト1つの時間は、1,259マイクロ秒・44.2マイクロ秒・0.3マイクロ秒](img/design-numbers.svg)
<p class="fig-caption">決まりを切りはなすと、試すのに準備が要らなくなり、速くなる（この教室のパソコンで測った値）。</p>

!!! question "考えてみよう　`A01-PROG-008-Q2`"

    - 層の決まりを、だれかがうっかり破ったときに気づくには、どうしますか。deps.py を使ったテストの形で答えてください。
    - 関数の中の import（`lazy`）は、層の違反として数えるべきでしょうか。数えないと、何が起きますか。

!!! info "現場では"

    層の決まりは、文書に書くだけでは守られません。import を調べるテストを用意し、毎回の確認で落ちるようにします（Python では、こうした決まりを書けるライブラリも使われています）。
    口（Protocol）は、外とつながるところ（データベース・外のサービス・時刻）にだけ作ります。中の部品にまで口を作ると、追いかける場所が増えるだけになります。

## AIの仕事を確かめよう

```text
cafe に「ポイントで支払う」機能を足してください。
```

| 確かめること | どう確かめるか |
|---|---|
| 決まりが domain に入っているか | ポイントの計算が、データベースを知らない関数になっているか |
| 依存の向き | `tools/inspect_deps.py` で、循環と層の違反が0件か |
| 口の数 | 新しい口が本当に外とのつながりのためか（ただの中の部品に Protocol を作っていないか） |

## レビューしよう　`A01-PROG-008-R1`

山田さんの作り直し：`04-prog/08-design/review/yamada_cafe/`（`__init__.py` に層の説明、`check_layers_yamada.py` が山田さんのチェック）

- あなたの deps.py で調べると、山田さんのチェックが見逃しているものが見つかります。どれを、なぜ見逃すのかを説明してください。
- 層の決まり（service → domain → infra）そのものにも問題があります。何が問題で、どう直しますか。

## Claudeと答え合わせしよう

```text
A01-PROG-008-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 依存は、変わりにくいもの（決まり）に向ける。変わりやすいもの（データベース・外のサービス）からは依存されない
    - 循環があると、輪の中の全部が一緒に変わる。読む順番によっては起動もできない
    - 手順は口だけを知り、本物は口に合わせる（依存性の逆転）。組み立ては1か所でする
    - 層の決まりは、テストで毎回確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 相対 import の行き先がずれる | `__init__.py` はそのフォルダ自身がパッケージ。普通のファイルは親のフォルダから数える |
| `from p.a import b` の行き先がおかしい | `p.a.b` がモジュールとしてあるかを先に見ているか |
| domain で時刻が要る | `datetime.now()` を呼ばず、時刻（または時）を引数で受け取る |
| service のテストで AttributeError | 口（ports）に決めたメソッドだけを使っているか（SqliteStore にしかないメソッドを呼んでいないか） |
| `scenario.py` で2回目の WELCOME が通る | 「初めての注文か」を、記録する前に数えているか |

!!! next "次のレベル"

    次のレッスンでは、作った部品を社内で配るためのパッケージを作ります。そのあと、誰も触れない古いコードを、今の動きを固定するテストで守りながら少しずつ書きかえます。
