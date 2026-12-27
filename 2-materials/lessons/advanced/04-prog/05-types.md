---
id: A01-PROG-005
title: 型を使いこなす（大きなコードに型を入れる）
level: 上級
area: プログラミング
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  mypy: "2.5"
sources:
  - title: "Python 3.14 ドキュメント：typing"
    url: "https://docs.python.org/3.14/library/typing.html"
  - title: "mypy：Common issues and solutions"
    url: "https://mypy.readthedocs.io/en/stable/common_issues.html"
  - title: "mypy：Using mypy with an existing codebase"
    url: "https://mypy.readthedocs.io/en/stable/existing_code.html"
  - title: "mypy：The mypy command line"
    url: "https://mypy.readthedocs.io/en/stable/command_line.html"
  - title: "mypy：The mypy configuration file"
    url: "https://mypy.readthedocs.io/en/stable/config_file.html"
---

# 型を使いこなす（大きなコードに型を入れる）

## このページでできるようになること

- ジェネリクス（`def first[T](...)`・`class Cache[K, V]`）で、中身の型を伝える関数とクラスを書ける
- TypedDict・Literal・Protocol で、辞書や「形が合えばよい」ものに型を付けられる
- 型のない古いコードに、少しずつ型を入れる手順と、mypy の設定の強さを説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/05-types/shop/` | 最初からある。型が付いていない、昔からの会員と注文のコード |
| `04-prog/05-types/tools/typecheck.py` | 最初からある。mypy の強さを変えてエラーを数える |
| `04-prog/05-types/review/yamada_types.py` | 最初からある（`A01-PROG-005-R1`で調べる） |
| `04-prog/05-types/generic.py` | 自分で作る（`A01-PROG-005-H1`） |
| `04-prog/05-types/typed_shop.py` | 自分で作る（`A01-PROG-005-H2`） |

このレッスンは、実験室のコンテナではなく、作業フォルダの `.venv`（mypy が入っている）で動かします。

## 案件の場面

!!! case "相談　本番で None の事故が続く"

    **北村CTOより：**
    会員を探す関数が None を返したときの事故が、今月3回ありました。コードは5年分あり、型は付いていません。全部に一度に型を付ける時間はありません。

    **山田さんより：**
    先週、型を入れて mypy --strict でエラー0件にしました。もう安全です。

## まずイメージをつかもう

!!! analogy "例えると"

    型は、厨房の受け渡し口の「形」です。

    - 丸い皿の口には丸い皿しか通らない。形が合わないものは、客席に出る前に止まる（mypy が動かす前に見つける）
    - 型を付けていない口は、何でも通る大きな穴（Any）。そこを通ったものは、もう誰も形を確かめない
    - Protocol は「この形なら、どこの店の皿でもよい」という口。同じ会社の皿（継承）でなくてよい

    **例えが合わないところ：** 本物の口と違い、Python の型は動かしているときには何も止めません。止めるのは、動かす前に mypy で調べたときだけです。

![壁に丸・四角・三角の穴がある。左の料理人が丸い皿を丸い穴に通し、三角の穴には四角い板が引っかかっている](img/types.webp)
<p class="fig-caption">形の合わないものは、受け渡し口で止まる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 型ヒント | `def f(x: int) -> str:` のように書く。動かすときには確かめない |
| 型を確かめる道具 | mypy などの道具は、実行の前に型の食いちがいを探す |
| 中身の型 | `list[int]` のように角かっこで書く。`dict[str, int]` は「str の鍵 → int の値」 |
| None | 値がないことを表す。<code>int &#124; None</code> は「int か None」 |
| ダックタイピング | 型の名前より、持っているメソッドを見て扱う。「鳴けばアヒル」 |

### 型は動かす前に調べるもの

![型のない関数はAnyを返すので、Noneかもしれない値を使ってもエラーが出ない。型を付けると、同じコードでエラーが見つかる様子を比べた図](img/types-any.svg)
<p class="fig-caption">型のない関数は Any を返す。Any にふれた値は、何をしても通ってしまう。</p>

| 決まり（説明の文書） | 中身 |
|---|---|
| 実行時 | Python は、関数や変数の型の注釈を、動かすときには確かめない |
| Any | どんな型も Any に代入でき、Any はどんな型にも代入できる（mypy は何も言わない） |
| 型のない関数 | 引数にも戻り値にも注釈がない関数は、中身を調べない。`--check-untyped-defs` で調べる |
| `--strict` | 決められた一連の、厳しい確かめをまとめて有効にする |
| `# type: ignore[コード]` | その行の、そのコードのエラーだけを消す。`--warn-unused-ignores` は、要らなくなった ignore を知らせる |
| 古いコードに入れる | 大きなコードなら一部から始める。準備ができていないモジュールは `ignore_errors` にする。モジュールごとの設定が役に立つ |

### ジェネリクスと Protocol

| 書き方（3.12から） | 意味 |
|---|---|
| <code>def first[T](xs: Sequence[T]) -&gt; T &#124; None</code> | 渡したものの中身の型が、戻り値に伝わる（`first([1, 2])` は <code>int &#124; None</code>） |
| `def group_by[T, K: Hashable](...)` | K は Hashable に限る（上限、bound） |
| `class Cache[K: Hashable, V]:` | クラスもジェネリクスにできる。`Cache[str, int]` |
| `class Member(TypedDict)` | キーごとに値の型が決まった辞書。実行時はただの dict |
| `Literal["gold", "normal"]` | その値だけ |
| `class Notifier(Protocol)` | 形（メソッドと型）が合えば、継承していなくても渡せる（構造的部分型） |

![Notifierの形に合うEmailNotifierはmypyで通り、引数の型が違うBadNotifierと引数が足りないLineNotifierはエラーになる様子を表した図](img/types-protocol.svg)
<p class="fig-caption">Protocol は形で決まる。runtime_checkable の isinstance は名前しか見ない。</p>

!!! question "考えてみよう　`A01-PROG-005-Q1`"

    - `shop/` は、mypy をふつうに動かすとエラーが0件です。でも `find_member` は None を返すことがあり、それを確かめずに使っています。なぜ mypy は何も言わないのでしょうか。
    - 5年分のコードに、一度に `--strict` をかけると、何が起きるでしょうか。どこから、どの順で型を入れますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ジェネリクス | 型を引数のように受け取り、中身の型を伝える関数やクラス |
| <span class="term-star">★</span>Protocol | 形（持っているメソッドと型）で決まる型。継承しなくてよい |
| ☆段階的な型付け | 型のあるところだけを調べ、少しずつ型を広げていく考え方 |
| ☆Any | どんな型とも行き来できる型。そこでは何も調べられない |
| ☆TypedDict | キーごとに値の型を決めた辞書の型 |
| ☆型の絞り込み | `if m is None` などのあとで、mypy が型を狭くすること |

## 自分で作ろう　`A01-PROG-005-H1`

**作るファイル：** `04-prog/05-types/generic.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 04-prog/05-types/generic.py
```

<!-- design:04-prog/05-types/generic.py -->
| 作るもの | すること |
|---|---|
| <code>first[T](xs: Sequence[T]) -&gt; T &#124; None</code> | 最初の要素。空なら `None` |
| `group_by[T, K: Hashable](items, key)` | `key(x)` ごとに分けた `dict[K, list[T]]`。中の順は来た順 |
| `Page[T]` | `@dataclass(frozen=True)`。`items: tuple[T, ...]`・`total: int`。`map[U](f) -> Page[U]` は items を変換した新しい Page |
| `Cache[K: Hashable, V]` | `Cache(limit=128)`（1未満は `ValueError`）。<code>get(k) -&gt; V &#124; None</code>・`put(k, v)`・`len`。いっぱいなら、いちばん長く使われていないものを消す |
| 型 | `mypy --strict` でエラーが0件。`Any` を使わない |
<!-- /design -->

```bash
python check.py A01-PROG-005-H1
```

チェックは、`reveal_type(first([1, 2]))` が `int | None` になるか、まちがった使い方を mypy が見つけるかも見ます。

## 自分で作ろう　`A01-PROG-005-H2`

**作るファイル：** `04-prog/05-types/typed_shop.py`（`shop/` の2つのファイルを、型を付けて1つにまとめ、まちがいを直す）

<!-- design:04-prog/05-types/typed_shop.py -->
| 作るもの | すること |
|---|---|
| `Member`・`Order` | TypedDict。Member は `name: str`・`points: int`・`rank: Literal["gold", "normal"]`。Order は `member: str`・`total: int`・`discount: float` |
| `MEMBERS`・<code>find_member(mid) -&gt; Member &#124; None</code> | `shop/members.py` と同じ会員 |
| `add_points(mid, amount) -> int` | いない会員は `KeyError` |
| `make_order(mid, items) -> Order` | items は `(コード, 単価, 個数)` の並び。gold なら discount 0.1、それ以外（いない会員も）0.0 |
| `receipt(order) -> str` | `"合計 750 円"` |
| `apply_coupon(order, code) -> Order` | `HALF` で始まるなら total を半分（切り捨て）にした新しい Order。元は変えない |
| `parse_order(raw: Mapping[str, object]) -> Order` | 外から来た値を `isinstance` で確かめる。member は str、total は0以上の int（bool は不可）、discount は0以上1未満の数。違えば `ValueError` |
| `Notifier`・`EmailNotifier`・`notify_all` | Protocol `send(to: str, body: str) -> bool`。EmailNotifier は継承せず、送った `(to, body)` を `sent` にためる。`notify_all` は成功した数 |
<!-- /design -->

```bash
python check.py A01-PROG-005-H2
```

## 測ってみよう

```bash
source ../.venv/bin/activate      # 1-workspace で
python 04-prog/05-types/tools/typecheck.py 04-prog/05-types/shop --show
python 04-prog/05-types/tools/typecheck.py 04-prog/05-types/typed_shop.py --show
```

次に、`shop/members.py` の `find_member` だけに型を付けます。`(mid: str) -> dict[str, object] | None` と書いて、もう一度動かします（終わったら元に戻します）。

![同じshopのコードで見つかったエラーの数。型なしは0件、find_memberだけに型を付けると4件、型を全部付けると6件](img/types-steps.svg)
<p class="fig-caption">型を足すほど、隠れていたまちがいが見えてくる。</p>

| 試したこと | 結果 |
|---|---|
| `shop/`（型なし）をふつうに調べる | エラー0件 |
| `find_member` だけ型を付け、`--check-untyped-defs` | None の値を添字で取っているところが4件 |
| 中身はそのままで型を全部付ける（TypedDict） | ふつうの設定で6件：None が4件、`"合計 " + int`、キーの書きまちがい `"totl"` |
| `add_points("M002", 0.5)` を動かす（型は int） | エラーにならず、ポイントが30.5になった |

!!! question "考えてみよう　`A01-PROG-005-Q2`"

    - `typed_shop.py` に `parse_order` があるのはなぜでしょうか。型の注釈を付けたのに、`isinstance` で確かめるのはむだではありませんか。
    - `Notifier` を、継承（`class EmailNotifier(Notifier)`）ではなく Protocol にすると、何がうれしいでしょうか。

!!! info "現場では"

    古いコードには、CI で mypy を動かし、新しく書くファイルと直したファイルだけを厳しくします。設定ファイルで、モジュールごとに強さを変えます。エラーの数を減らすのではなく、None・キーの書きまちがい・型の取りちがえを見つけるのが目的です。
    外から来る値（JSON・フォーム・データベース）は、型の注釈では守れません。入口で確かめるか、確かめる仕組みを持つライブラリを使います。

## AIの仕事を確かめよう

```text
この関数に型ヒントを付けて、mypy --strict を通してください。
（ここに shop/orders.py の make_order を貼る）
```

| 確かめること | どう確かめるか |
|---|---|
| `Any`・`cast`・`# type: ignore` で通していないか | 検索する。使うなら理由があるか |
| None の場合を扱っているか | `find_member` の戻り値を `if m is None` などで確かめているか |
| 型が広すぎないか | `dict[str, Any]` ではなく TypedDict になっているか。`reveal_type` で見る |

## レビューしよう　`A01-PROG-005-R1`

山田さんのコード：`04-prog/05-types/review/yamada_types.py`（先頭に、山田さんのメモがある）

- 「mypy --strict でエラー0件」なのに、何が守られていないかを、動かして示してください（`price` が文字の行・`LineNotifier` を渡す など）。
- メモの5つの考えを、それぞれ確かめてください。

## Claudeと答え合わせしよう

```text
A01-PROG-005-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 型は動かす前に調べるもの。実行時には何も止めない
    - 型のない関数・Any にふれた値は、調べられない。エラー0件でも安全とは限らない
    - 古いコードには、境目（よく使われる関数の戻り値）から型を入れ、少しずつ厳しくする
    - ジェネリクスで中身の型を伝え、Protocol で「形が合えばよい」を表す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `reveal_type` が `Any` や `object` になる | 引数や戻り値に型を付けたか。`dict`・`list` に中身の型を書いたか |
| <code>Value of type "... &#124; None" is not indexable</code> | `if m is None:` で先に扱ったか |
| TypedDict に新しいキーを足すとエラー | `{**order, "total": ...}` で、決めたキーだけの新しい辞書を作る |
| `isinstance(x, Notifier)` で TypeError | Protocol に `@runtime_checkable` が要る。それでも名前しか見ない |
| `K: Hashable` の書き方でエラー | Python 3.12以上か。mypy に `--python-version 3.14` を渡しているか |

!!! next "次のレベル"

    次のレッスンでは、小さな言語を作ります。店舗が自分で割引のルールを書けるように、字句解析・構文解析・評価を作ります。
