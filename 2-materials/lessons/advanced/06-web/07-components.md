---
id: A01-WEB-007
title: 画面を部品に分ける（APIの型を共有する）
level: 上級
area: Web
required: false
time_min: 90
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  docker: "29"
  typescript: "7.1"
  node: "24"
sources:
  - title: "React：Rendering Lists（key）"
    url: "https://react.dev/learn/rendering-lists"
  - title: "React：Preserving and Resetting State"
    url: "https://react.dev/learn/preserving-and-resetting-state"
  - title: "TypeScript Handbook：Everyday Types（any・noImplicitAny）"
    url: "https://www.typescriptlang.org/docs/handbook/2/everyday-types.html"
  - title: "JSON Schema：Structuring a complex schema（$defs・$ref）"
    url: "https://json-schema.org/understanding-json-schema/structuring"
---

# 画面を部品に分ける（APIの型を共有する）

## このページでできるようになること

- API の schema から TypeScript の型を作り、API が変わったときに壊れる場所を、動かす前に見つけられる
- 画面の部品の木の「前と後の差分」を自分で計算し、一覧に key が要る理由を、操作の数と状態の動きで説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/07-components/api/menu.v1.schema.json`・`menu.v2.schema.json` | 最初からある。メニューの API の応答の形（v2 で `price` が `priceYen` に変わる） |
| `06-web/07-components/lab/` | 最初からある。TypeScript の小さな画面（`components.ts`）と、山田さんの部品（`yamada/components.ts`） |
| `06-web/07-components/tools/gen_types.py` | 最初からある。自分の `schema_ts.py` で `lab/src/api.ts` を作る |
| `06-web/07-components/tools/vdom_bench.py` | 最初からある。自分の `vdom.py` で、並べかえの差分を数える |
| `06-web/07-components/review/yamada_components.md` | 最初からある。山田さんの案（`A01-WEB-007-R1`で調べる） |
| `06-web/07-components/schema_ts.py` | 自分で作る（`A01-WEB-007-H1`） |
| `06-web/07-components/vdom.py` | 自分で作る（`A01-WEB-007-H2`） |

前のレッスン（`A01-WEB-003`）で、古いアプリを壊さない API の変え方を学びました。この任意のレッスンでは、画面の側から API の変更を受け止める仕組みを作ります。

## 案件の場面

!!! case "相談　画面の作り直しで「undefined円」"

    **鈴木さん（データ）より：**
    API の人が `price` を `priceYen` に変えた日から、メニューの値段が「undefined円」になりました。誰も気づかず、半日そのままでした。

    **山田さんより：**
    型は部品ごとに書き写して、合わないところは `any` にしました。`tsc` は誤りなしでした。

    **黒田さん（DB）より：**
    型を 1 か所から作れば、変わった日に気づけます。それと、一覧で印を付けた品が、並べかえたら別の品に移ったという報告もあります。

## まずイメージをつかもう

!!! analogy "例えると"

    木の札を組み合わせて作る、メニューの板です。

    - 札のくぼみの形（型）が板と合わないと、はまらない。形が変わったら、はめる前に分かる
    - 形を見ずに押しこむ（`any`）と、はまったように見えて、あとで崩れる
    - 札に色の札（key）を付けておくと、並べかえても、どの札がどれか分かる

    **例えが合わないところ：** 本物の札は、形が合わなければ物理的にはまりません。TypeScript の型は、`tsc` で確かめたときにだけ効きます。動いているときには、型は残っていません。

![作業台の上で、くぼみの形が合う木の札だけがメニューの板にはまる。形の違う札は人が止め、奥では色の札を付けた品が順番を変えて流れる](img/components.webp)
<p class="fig-caption">形が合うかは、はめる前に確かめる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 部品（コンポーネント） | 画面の一部を返す関数。`MenuRow` は 1 行、`MenuList` は一覧 |
| props | 部品に渡す値 |
| TypeScript | JavaScript に型を足した言語。`tsc` で型を確かめ、JavaScript に変える |
| JSON Schema | JSON の形を書く決まり。`$defs` に部品の形を置き、`$ref` で指す |

### 公式の説明より

| こと | 説明 |
|---|---|
| `any` | どんな項目にも触れられ、それ以降の型の確かめが止まる。`noImplicitAny` で、知らないうちの `any` を誤りにできる |
| React の key | 配列のどの項目がどの部品か、を React に教える。並べかえ・追加・削除のときに対応を取るため |
| 位置を key にする | 項目の順が変わると、分かりにくい不具合のもとになる。その場で作る key（乱数など）も使わない |
| 状態の持ち方 | React は、部品が木のどの位置にあるかで、状態を対応させる |

!!! question "考えてみよう　`A01-WEB-007-Q1`"

    - 山田さんの部品は `any` を使っていて、`tsc` は誤りなしでした。API が `price` を `priceYen` に変えたとき、なぜ誰も気づかなかったのでしょう。
    - 一覧の行に key を付けないと、並べかえたときに何が起きると思いますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>型の共有 | API の形（schema）から型を作り、画面とサーバーで同じものを使うこと |
| <span class="term-star">★</span>key | 一覧の項目に付ける、変わらない名前。並べかえても対応が取れる |
| ☆差分（diff） | 前の画面と後の画面の違いを、最小の操作にすること |
| ☆`any` | 型の確かめを止める型。使うと、変更の知らせが消える |

## 実験の準備

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
docker run --rm -v "$PWD/06-web/07-components/lab:/app" -w /app node:24-slim npm ci
```

TypeScript（7.1.2）と Node.js の型を、`lab/node_modules/` に入れます。

## 自分で作ろう　`A01-WEB-007-H1`

**作るファイル：** `06-web/07-components/schema_ts.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:06-web/07-components/schema_ts.py -->
| 作るもの | すること |
|---|---|
| `ts_type(schema)` | integer・number は `number`、配列は `T[]`、`["string", "null"]` は <code>string &#124; null</code>、enum は文字の合併、`$ref` は名前 |
| `to_typescript(schema)` | ルート（title）と `$defs` を、名前の順の `export interface` にする。required でない項目は `?` |
| `breaking_changes(old, new)` | 古い型で読んでいる画面が壊れる変更：`removed`・`type-changed`・`became-optional`（応答に項目が増えるだけなら数えない） |
<!-- /design -->

```bash
python check.py A01-WEB-007-H1
python 06-web/07-components/tools/gen_types.py v1
docker run --rm -v "$PWD/06-web/07-components/lab:/app" -w /app node:24-slim npx tsc --noEmit
python 06-web/07-components/tools/gen_types.py v2      # もう一度 tsc を動かす
```

## 自分で作ろう　`A01-WEB-007-H2`

**作るファイル：** `06-web/07-components/vdom.py`（標準ライブラリだけ）

<!-- design:06-web/07-components/vdom.py -->
| 作るもの | すること |
|---|---|
| `El`・`h(tag, props, *children)` | 部品の木。props の `key` は、その要素の名前 |
| `render(node)` | HTML の文字列。文字はエスケープし、`key` は出さない |
| `diff(old, new)` | `(操作, 位置, 中身)` のリスト：`create`・`remove`・`replace`・`set_text`・`set_prop`・`remove_prop`・`move` |
| key のある子 | key で対応を取る。動かす数は、残る並びのうち「増えていく、いちばん長い並び」を動かさないことで少なくする |
| key のない子・`count(ops)` | 位置どうしで比べる。操作の種類ごとの数 |
<!-- /design -->

```bash
python check.py A01-WEB-007-H2
python 06-web/07-components/tools/vdom_bench.py
```

## 測ってみよう

![schemaから作った型を使う部品は、項目名の変更をtscが動かす前に知らせた。anyを使った山田さんの部品は誤りが出ず、動かすとundefined円と表示した](img/comp-types.svg)
<p class="fig-caption">型を 1 か所から作ると、変更の日に、直す場所が分かる。</p>

- v1 の型では、`tsc` は誤りなし。v2 の型に作り直すと、`breaking_changes` は `MenuItem.price removed` を示した
- `tsc` は `components.ts(14,86)` に「`price` は `MenuItem` にない」と出した。直す場所は 1 か所だった
- `item.priceYen` に直すと、「ブレンド 420円」と表示された
- 山田さんの部品は、`tsc` で誤りが出なかった。動かすと「ブレンド undefined円」になり、名前の `<b>` がそのまま HTML に入った

![keyがあると、最後の1つを先頭へ動かしても操作は1回。keyがないと、100行の文字をすべて書きかえる](img/comp-keys.svg)
<p class="fig-caption">key があれば、動いた分だけ。なければ、位置ごとに全部書きかえる。</p>

![最後の品を先頭へ動かすと、keyありでは印がメニュー0と一緒に動く。keyなしでは印が1行目に残り、メニュー99に付いて見える](img/comp-state.svg)
<p class="fig-caption">「印を付けた品が別の品に移った」報告の正体。</p>

- 100 行で最後の 1 つを先頭へ動かすと、key ありは `move` 1 回、key なしは `set_text` 100 回だった
- key なしでは、1 行目の要素はそのまま使われ、文字だけが書きかわる。1 行目のチェックの印は、新しく先頭へ来たメニュー 99 のものに見える
- 全部を逆の順にすると、key ありでも `move` が 99 回になった。順が全部変われば、動かす数も増える

!!! question "考えてみよう　`A01-WEB-007-Q2`"

    - key に「配列の位置（0, 1, 2 …）」を使うと、key なしと比べて何が変わりますか。変わりませんか。
    - `api.ts` を schema から作ったあと、使いやすいように手で直すと、何が困りますか。

!!! info "現場では"

    API の schema（OpenAPI など）から、画面の型を自動で作る道具がよく使われます。CI で「作り直した型に差分がないか」と `tsc` を動かし、API の変更を画面の側で受け止めます。
    一覧の key には、データベースの ID のような、項目が変わらない限り変わらない値を使います。

## AIの仕事を確かめよう

```text
このメニューの API を表示する React の部品を作ってください。
```

| 確かめること | どう確かめるか |
|---|---|
| 型の出どころ | API の schema から作った型を使っているか。部品の中に型を書き写していないか |
| `any` | `any` や `as any` で誤りを消していないか |
| key | 一覧に、変わらない ID を key にしているか。位置や乱数ではないか |
| エスケープ | 名前を HTML の文字列に直接入れていないか（`dangerouslySetInnerHTML` など） |
| 確かめた跡 | `tsc --noEmit` を動かしたか |

## レビューしよう　`A01-WEB-007-R1`

山田さんの案：`06-web/07-components/review/yamada_components.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `schema_ts.py`・`vdom.py` と、`tsc` の結果で説明してください。
- 直した方針を書いてください。

## Claudeと答え合わせしよう

```text
A01-WEB-007-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 型は API の schema から 1 か所で作り、画面とサーバーで共有する。手で直さない
    - `any` は型の確かめを止め、API の変更の知らせを消す
    - 型は `tsc` で確かめたときだけ効く。動いているときの値は、別に守る（エスケープ・検査）
    - 一覧の key は、変わらない ID にする。key がないと、位置で使い回され、状態が別の項目に移る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `tsc` が `api.js` を見つけられない | 先に `gen_types.py` で `api.ts` を作ったか |
| `node:fs` が見つからない | `npm ci` で `@types/node` を入れたか |
| 並べかえで `move` が多すぎる | 増えていく、いちばん長い並びを動かさないようにしたか |
| key なしの差分で `move` が出る | key のない子は、位置どうしで比べているか |

!!! next "次のレベル"

    次の `A01-WEB-008` では、「画面が押せない」という報告を、E2E テストとアクセシビリティの確かめ方で調べます。
