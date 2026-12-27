---
id: A01-WEB-003
title: APIの設計（古いアプリが壊れた）
level: 上級
area: Web
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  docker: "29"
  sqlite: "3.46"
sources:
  - title: "RFC 9110：HTTP Semantics（9.2.2 Idempotent Methods）"
    url: "https://www.rfc-editor.org/rfc/rfc9110"
  - title: "RFC 9457：Problem Details for HTTP APIs"
    url: "https://www.rfc-editor.org/rfc/rfc9457"
  - title: "The Idempotency-Key HTTP Header Field（IETF の草案）"
    url: "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"
  - title: "RFC 9745：The Deprecation HTTP Response Header Field"
    url: "https://www.rfc-editor.org/rfc/rfc9745"
  - title: "RFC 8594：The Sunset HTTP Header Field"
    url: "https://www.rfc-editor.org/rfc/rfc8594"
  - title: "Stripe API Reference：Idempotent requests"
    url: "https://docs.stripe.com/api/idempotent_requests"
---

# APIの設計（古いアプリが壊れた）

## このページでできるようになること

- やり直しても二重にならない注文の API を、冪等キーで作れる
- offset とカーソルのページ分けを作り、読んでいるあいだの追加・取り消しと、深いページの速さで比べられる
- エラーを決まった形（Problem Details）で返し、古いアプリを壊さずに API を変える手順を書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/03-api/tools/orders_server.py` | 最初からある。注文の API（練習用）。あなたの `paging.py` と `idem.py` を使う |
| `06-web/03-api/tools/register.py` | 最初からある。レジのまね。返事が来なければやり直す |
| `06-web/03-api/tools/pager.py` | 最初からある。注文の一覧を最後まで読み、重なりと読み落としを数える |
| `06-web/03-api/tools/deep_page.py` | 最初からある。100万件で、深いページの速さを測る |
| `06-web/03-api/review/` | 最初からある（`A01-WEB-003-R1`で調べる） |
| `06-web/03-api/paging.py` | 自分で作る（`A01-WEB-003-H1`） |
| `06-web/03-api/idem.py` | 自分で作る（`A01-WEB-003-H2`） |

## 案件の場面

!!! case "相談　古いアプリが壊れた"

    **北村CTOより：**
    先月、注文の API を少し直したら、古い版のアプリを使っている店で、注文の画面が開かなくなりました。電波の悪い店では、同じ注文が2回入ることもあるそうです。来月、山田さんが API の v2 を作ります。

    **山田さんより：**
    v2 の計画を書きました。v1 の名前のわかりにくいところも、全部直します。

## まずイメージをつかもう

!!! analogy "例えると"

    API は、お店と本店のあいだの「荷物の形」の約束です。

    - 荷物の形を急に変えると、古い郵便受けの家には入らない（古いアプリが壊れる）
    - 新しい形を足すのはよい。古い形も、みんなが新しい郵便受けにするまで配り続ける
    - 荷物に「受付番号」を書いておけば、同じ荷物が2回届いても、本店は1回だけ受け付けられる（冪等キー）

    **例えが合わないところ：** 本物の郵便受けは見ればわかりますが、API では、どの店がどの版のアプリを使っているかは、記録を数えないとわかりません。

![左の家には細長い郵便受けがあり、配達の人が持つ星の形の荷物は入らない。右の家には星の形の口がある。台車には、四角い箱と星の荷物の両方が積んである](img/api.webp)
<p class="fig-caption">新しい形を足しても、古い形を急にやめない。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| REST の形 | 名詞の URL（/orders）に、動詞のメソッド（GET・POST）を組み合わせる |
| ステータスコード | 2xx は成功。4xx は頼んだ側の誤り。5xx はサーバーの誤り |
| リトライ | 返事が来ないとき、同じ頼みをもう一度送る |
| 冪等 | 何回送っても、1 回送ったのと同じ結果になること |
| JSON | API でよく使うデータの形。辞書・リスト・文字列・数を書ける |

### やり直してよいリクエスト

RFC 9110 では、同じリクエストを何回送っても、サーバーへの効き目が1回と同じになるメソッドを「冪等」と呼びます。GET・HEAD などの安全なメソッドと、PUT・DELETE が冪等です。POST は冪等ではありません。冪等でないリクエストは、自動でやり直すべきではない、とされています。

![返事が途中で消えたあと、レジがやり直す流れ。冪等キーがないと注文が二重にでき、冪等キーがあると前の返事が返ることを示す図](img/api-retry.svg)
<p class="fig-caption">本店は注文を作ったのに、返事だけが消える。レジからは、届かなかったのと区別できない。</p>

そこで、レジが注文ごとに1つの「冪等キー」（UUID など）を作り、やり直すときも同じキーを送ります。本店は、キーごとに最初の返事をとっておき、同じキーには、その返事をもう一度返します。

| 場合 | 本店の返事（IETF の草案 `Idempotency-Key`） |
|---|---|
| 初めてのキー | ふつうに処理して、返事をキーと一緒にとっておく |
| 済んだキー・同じ中身 | とっておいた返事を返す（処理しない） |
| 済んだキー・違う中身 | 422（同じキーを違う注文に使っている） |
| まだ処理中のキー | 409（あとでやり直してもらう） |
| キーがない | 400 |

この `Idempotency-Key` ヘッダーは、2026年12月の時点では、IETF でまだ草案です。Stripe の API では、キーは255文字まで、v1 の API では24時間たつと消える、と説明されています。

### エラーの形

RFC 9457 の Problem Details は、エラーを決まった JSON で返す形です。`Content-Type` は `application/problem+json` です。

| メンバー | 中身 |
|---|---|
| `type` | 問題の種類を表す URI。`about:blank`（書かないときもこれ）なら、状態コードのとおりの意味 |
| `title` | 種類の短い説明 |
| `status` | 状態コード（本当の状態コードと同じにする） |
| `detail` | 今回の問題の説明 |
| `instance` | 今回の問題を表す URI |

ほかのメンバーを足してもよく、受け取る側は、知らないメンバーを無視します。

### ページ分け

![offsetでページ分けすると、新しい注文が入ったときに前のページの注文がまた出る。カーソルなら最後に読んだ注文の続きから読めることを示す図](img/api-paging.svg)
<p class="fig-caption">offset は「何件目から」、カーソルは「どの注文の続きから」。</p>

カーソルは、最後に読んだ注文の並べ替えのキー（`created` と `id`）を、URL に書ける文字列へ変えたものです。`created` が同じ注文があっても順が決まるように、`id` も並びのキーに加えます。

!!! question "考えてみよう　`A01-WEB-003-Q1`"

    - レジは「注文を作る」を `POST /orders` で送っています。返事が来ないとき、自動でやり直してよいですか。
    - もし `PUT /orders/R00123`（レシート番号を URL に入れて「この注文をこの中身にする」）で送るなら、どうですか。
    - 冪等キーを、注文ごとではなく、レジを起動したときに1つだけ作ると、何が起きますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>冪等 | 何回送っても、効き目が1回と同じ |
| <span class="term-star">★</span>冪等キー | やり直しでも同じリクエストだとわかるように付ける、一意の文字列 |
| <span class="term-star">★</span>カーソル（ページ分け） | 「どの続きから」を表す文字列。offset の代わりに使う |
| <span class="term-star">★</span>Problem Details | エラーを `type`・`title`・`status` などの決まった JSON で返す形 |
| <span class="term-star">★</span>後方互換 | 新しい版にしても、古い使い方がそのまま動くこと |
| ☆Deprecation・Sunset | もう使わないでほしい / いつ止めるか、を伝えるヘッダー |

## 自分で作ろう　`A01-WEB-003-H1`

**作るファイル：** `06-web/03-api/paging.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 06-web/03-api/paging.py
```

注文は `{"id", "created", "store", "total"}` の辞書です。並びは、`created` の大きい順、同じなら `id` の大きい順（新しい順）です。

<!-- design:06-web/03-api/paging.py -->
| 作るもの | すること |
|---|---|
| `encode_cursor(values)` | 辞書を、キーの順に並べた JSON（空白なし）にし、base64url にして末尾の `=` を外す。同じ中身なら、キーの順によらず同じ文字列 |
| `decode_cursor(s)` | `encode_cursor` の逆。読めないとき、辞書でないとき、キーが `created` と `id` の2つでないときは `ValueError` |
| `offset_page(rows, offset, limit)` | 新しい順に並べて、`offset` 番目から `limit` 件。`(ページ, 次の offset)`。続きがなければ次は `None` |
| `keyset_page(rows, limit, cursor=None)` | カーソルの注文より古い（`(created, id)` が小さい）ものから `limit` 件。`(ページ, 次のカーソル)`。次のカーソルはページの最後の注文から作る。続きがなければ `None` |
| `offset_sql(limit, offset)` | `(SQL, パラメータ)`。`orders` 表から `id, created, store, total` を、新しい順に `LIMIT ? OFFSET ?` で |
| `keyset_sql(limit, cursor=None)` | `(SQL, パラメータ)`。カーソルがあれば `WHERE (created, id) < (?, ?)`。続きがあるかを知るため、`limit+1` 件取る。`OFFSET` は使わない |
<!-- /design -->

```bash
python check.py A01-WEB-003-H1
```

## 自分で作ろう　`A01-WEB-003-H2`

**作るファイル：** `06-web/03-api/idem.py`

<!-- design:06-web/03-api/idem.py -->
| 作るもの | すること |
|---|---|
| `problem(status, title, detail=None, type="about:blank", instance=None, **ext)` | Problem Details の辞書。`None` のものは入れない。`ext` はそのまま足す |
| `fingerprint(method, path, body)` | リクエストの指紋（SHA-256 の16進64文字）。メソッド（大文字）・パス・中身から作る。中身が JSON なら、キーの順に並べて空白をなくしてから。JSON でなければバイトのまま |
| `IdempotencyStore(ttl=86400, clock=time.time)` | キーごとに、指紋・状態（処理中・済み）・返事・時刻をとっておく。何本ものスレッドから同時に使える |
| `begin(key, fp)` | `("new", None)`・`("replay", 返事)`・`("conflict", problem)`（409、処理中）・`("mismatch", problem)`（422、指紋が違う）のどれか。`ttl` 秒を過ぎたキーは、ないものとする |
| `finish(key, response)`・`fail(key)` | 返事をとっておき、済みにする / キーを消して、やり直せるようにする |
| `purge()` | `ttl` 秒を過ぎたキーを消し、消した数を返す |
| `handle(store, key, method, path, body, do)` | `(状態コード, 辞書, 再送か)` を返す。キーがなければ400。済みなら、とっておいた返事（再送か＝`True`）。409・422 は problem をそのまま。新しければ `do()`（`(状態コード, 辞書)` を返す）を1回動かす。`do()` が例外なら `fail` して500 |
<!-- /design -->

```bash
python check.py A01-WEB-003-H2
```

できたら、コンテナの中で注文の API を動かし、返事を20%消して、レジのまねで200件送ります。

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/06-web/03-api
python3 tools/orders_server.py 9000 --drop 0.2 &
python3 tools/register.py 9000 200
```

## 測ってみよう

### やり直しで、注文は何件できたか

| 設定 | やり直した回数 | レジがあきらめた注文 | 本店にできた注文 | 二重の注文 |
|---|---|---|---|---|
| 冪等キーなし（`--drop 0.2`） | 60 | 1 | 260 | 60 |
| 冪等キーあり（`--idem --drop 0.2`） | 48 | 0 | 200 | 0 |

- 冪等キーなしでは、やり直すたびに注文が増え、200件のつもりが260件になりました
- レジがあきらめた1件も、本店では作られていました。レジの画面では「失敗」、本店では「成功」です
- キーありでは、やり直しの返事に `Idempotent-Replayed: true` が付き、最初の注文の番号が返りました

同じキーで、処理中に2回目を送ると409、違う中身で送ると422、キーなしは400が、どれも `application/problem+json` で返りました。

```json
{"type": "about:blank", "title": "Conflict", "status": 409, "detail": "同じ冪等キーのリクエストを、まだ処理しています"}
```

### 読んでいるあいだに、注文が入ったり消えたりする

2000件の注文を、20件ずつ最後まで読みました。読んでいるあいだ、1秒に約10件の注文が入り、約5件が取り消されます。3回ずつ測りました。

| ページ分け | 2回読んだ注文 | 読み落とした注文 |
|---|---|---|
| offset | 48・45・46 | 6・5・5 |
| カーソル | 0・0・0 | 0・0・0 |
| どちらも（注文が動かないとき） | 0 | 0 |

注文が動かないときは、どちらも同じ結果です。手元の試験で問題が見えないのは、このためです。

### 深いページの速さ

![SQLiteの100万件で、offsetは深いページほど遅くなり、100万件目で約11ミリ秒。カーソルはどの深さでも約0.008ミリ秒のままであることを示すグラフ](img/api-deep.svg)
<p class="fig-caption">offset は、飛ばす件数のぶん読む。カーソルは、索引で続きの場所に直接行く。</p>

```bash
python3 tools/deep_page.py
```

offset では、1ページを取る時間が、飛ばす件数にほぼ比例して増えました（10万件目で1.1ミリ秒、100万件目で11ミリ秒）。カーソルは、どの深さでも約0.008ミリ秒でした。取れた20件は、同じ位置ならどちらも同じでした。

!!! question "考えてみよう　`A01-WEB-003-Q2`"

    - offset で、注文が2回出たり、読み落としたりしたのはなぜですか。追加と取り消しで、それぞれ説明してください。
    - カーソルにすると、できなくなることは何ですか。並びのキーに `created` だけを使うと、何が起きますか。

!!! info "現場では"

    注文や支払いのように二重になると困る API は、冪等キーを必須にします。キーをとっておく期間（たとえば24時間）は、レジがやり直す期間より長くします。
    一覧の API は、最初からカーソルで作ることが増えています。並びのキーには、一意になる列（`id`）を必ず含めます。

## AIの仕事を確かめよう

```text
注文を作る API で、通信が切れたときにレジがやり直すと、注文が二重になります。どう直せばよいですか。
```

| 確かめること | どう確かめるか |
|---|---|
| サーバー側の対策があるか | 「やり直さない」「タイムアウトを長くする」だけでなく、冪等キーで1回だけ処理する話があるか |
| キーの作り方 | 注文ごとに作り、やり直しでは同じキーを使う、と言っているか |
| 処理中・違う中身の扱い | 同じキーが同時に来たとき、違う中身で来たときの返事が決まっているか |
| 実際に | 言われたとおりに `idem.py` を直し、`--drop 0.2` で `register.py` を動かして、二重の注文が0件になるかを測る |

## レビューしよう　`A01-WEB-003-R1`

山田さんの計画：`06-web/03-api/review/v2_plan.md`。今も使われている古いアプリの一部：`review/old_app.py`。本店の API の記録（1日分）：`review/access.log`。

- 計画の1〜5を、古いアプリ（1.x）で1つずつ確かめてください。どの変更で、古いアプリのどの行が壊れますか。
- `access.log` から、古いアプリを使っている店の数を数えてください。1月11日に切り替えると、何店に影響しますか。
- 古いアプリを壊さずに v2 へ移る手順を書いてください。

```mermaid
flowchart LR
  A["v2 を足す<br>（v1 はそのまま）"] --> B["v1 に<br>Deprecation を付ける"] --> C["v1 を使う店を<br>記録で数える"] --> D["0 になったら<br>Sunset の日に止める"]
```

## Claudeと答え合わせしよう

```text
A01-WEB-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 返事が消えると、届いたかはわからない。二重になると困る操作は、冪等キーで1回だけ処理する
    - 一覧は、カーソルでページ分けする。追加・取り消しがあっても重ならず、深いページでも遅くならない
    - エラーは決まった形（Problem Details）で返す。形を変えると、エラーを読むアプリも壊れる
    - API は、足すのはよいが、名前や形を変えたり消したりしない。変えるなら新しい版を足し、古い版を使う店がいなくなるまで残す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| カーソルが URL で壊れる | 普通の base64 の `+`・`/`・`=` は URL で特別な意味を持つ。`urlsafe_b64encode` を使い、`=` を外しているか |
| カーソルの読み込みで `=` が足りないと言われる | 外した `=` を、長さが4の倍数になるように戻してから読む |
| 処理中に2回目が来ると、2回処理される | 「見る」と「処理中にする」を、同じロックの中で行っているか |
| やり直しで、キーが毎回変わる | キーは、やり直しのループの外（注文ごと）で作る |
| サーバーが `Address already in use` | 前の `orders_server.py` が残っている。`kill %1` で止める |

!!! next "次のレベル"

    次のレッスンでは、会員のログインを外のサービスに任せる OAuth 2.0 と OpenID Connect を、自分で作って確かめます。
