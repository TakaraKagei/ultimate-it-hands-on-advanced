---
id: A01-CAP-001
title: 要件と設計（こもれびの日に向けて）
level: 上級
area: 総合プロジェクト
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
sources:
  - title: "OpenAPI Specification v3.1.0"
    url: "https://spec.openapis.org/oas/v3.1.0"
  - title: "RFC 9110：HTTP Semantics"
    url: "https://www.rfc-editor.org/rfc/rfc9110"
  - title: "IETF HTTPAPI：The Idempotency-Key HTTP Header Field（Internet-Draft）"
    url: "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"
---

# 要件と設計（こもれびの日に向けて）

## このページでできるようになること

- 打ち合わせのメモから、いちばん混む 1 秒・台数・止まってよい時間を計算できる
- 前提が変わると答えがどれだけ動くかを示し、見積もりの幅を説明できる
- お客さまとの約束を、OpenAPI 3.1 の API の仕様に書き表せる
- AI が書いた API の案を、約束と比べて足りないところを見つけられる

## このレッスンで使うファイル

この章では、1 つのフォルダ `17-cap/day/` を 7 つのレッスンで育てます。

| ファイル・フォルダ | 使い方 |
|---|---|
| `17-cap/day/fixtures/meeting.md` | 最初からある。打ち合わせのメモ |
| `17-cap/day/fixtures/assumptions.json` | 最初からある。メモから読み取った数 |
| `17-cap/day/tools/run_estimate.py` | 最初からある。見積もりと、前提を変えたときの台数を出す |
| `17-cap/day/tools/promises.py` | 最初からある。API の仕様が約束を書き表しているかを確かめる |
| `17-cap/day/review/ai_openapi.json` | 最初からある。AI が書いた API の案（`A01-CAP-001-R1`で調べる） |
| `17-cap/day/spec/estimate.py` | 自分で作る（`A01-CAP-001-H1`） |
| `17-cap/day/spec/openapi.json` | 自分で作る（`A01-CAP-001-H2`）。次のレッスンから、この仕様どおりに作る |

## 案件の場面

!!! case "相談　こもれびの日に、限定ブレンドを5,000袋"

    **店長より：**
    3 月 1 日に「こもれびの日」をします。限定ブレンドを 5,000 袋、アプリだけで売ります。去年はアプリが止まって、お客さまに怒られました。今年は止めたくありません。

    **黒田さんより：**
    打ち合わせのメモを `fixtures/meeting.md` に置きました。何台用意すればよいか、数字で教えてください。

    **山田さんより：**
    API の仕様は、AI に書いてもらいました（`review/ai_openapi.json`）。形はそろっているので、これで作り始めてよいと思います。

## まずイメージをつかもう

!!! analogy "例えると"

    お祭りの屋台の準備です。

    - 「去年は何人来て、いちばん混む時間に何人並んだか」から、鉄板を何枚、人を何人用意するかを決める（見積もり）
    - 「1 人 5 袋まで」「売り切れたらすぐ伝える」「同じ人が 2 回並んでも 2 回は売らない」を、店の決まりとして紙に書いて貼る（API の仕様）
    - 決まりが紙になっていれば、手伝いの人も、あとから来た人も、同じように動ける

    **例えが合わないところ：** 屋台なら当日に人を足せますが、サーバーは足すのに時間がかかります。そのうえ、混むのは売り始めの 10 分に集中します。前もって数字で決めておく必要があります。

![ハートで囲んだ日のあるカレンダーを指さし、電卓を持つ人と、チェックの付いたカードを掲げる人がいる。机にはコーヒーの袋、砂時計、四角と矢印でスマートフォンにつながる図がある](img/design.webp)
<p class="fig-caption">その日に向けて、数と約束を決める。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 非機能要件 | 速さ・量・可用性を数字で決める。いちばん混むときで考える（16 章 非機能要件を数字にする） |
| エラーバジェット | 可用性の目標から、止まってよい時間を出す（16 章 非機能要件を数字にする） |
| べき等 | 同じ頼みを何回送っても、結果が 1 回と同じ（16 章 キューの上級） |
| 429 と Retry-After | 混みすぎたら断り、待つ時間を伝える（16 章 レート制限とバックプレッシャー） |
| REST API | URL とメソッドで操作を表す（中級 17 章） |

### 公式の説明・資料より

| こと | 説明 |
|---|---|
| OpenAPI のパラメータ | `in` で置き場所を決める（path・query・header・cookie） |
| ヘッダーの注意 | `in` が `header` で、名前が `Accept`・`Content-Type`・`Authorization` のパラメータは無視される。ログインは `securitySchemes` で書く |
| ログインの書き方 | `securitySchemes` の `type: http` と `scheme` で、Authorization ヘッダーの方式（bearer など）を書く |
| 応答のヘッダー | 応答の `headers` に、返すヘッダー（Retry-After など）を書ける |
| operationId | 操作を見分ける名前。API の中で重ならないようにする |
| 404 で隠す | 禁じた資源が「あること」を隠したいサーバーは、403 の代わりに 404 を返してよい（RFC 9110） |
| Retry-After | 日時か、待つ秒数（0 以上の整数）で返す（RFC 9110） |
| Idempotency-Key | クライアントが作る値で、同じ頼みの送り直しを見分ける（IETF で検討中の Internet-Draft で、まだ RFC ではない） |

!!! question "考えてみよう　`A01-CAP-001-Q1`"

    - 1 日の平均（1 秒あたり）で台数を決めると、何が起きるでしょう。メモの数で計算してください。
    - 在庫の残りの数をアプリにそのまま出さず、「たくさん・残りわずか・売り切れ」にするのは、なぜよいのでしょう。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>OpenAPI | HTTP の API の仕様を、JSON か YAML で書く決まり。道具が読める |
| <span class="term-star">★</span>Idempotency-Key | 同じ注文の送り直しを見分けるために、アプリが付けるヘッダー |
| <span class="term-star">★</span>見積もりの幅 | 前提を変えたときに答えが動く範囲。1 つの数だけで決めない |
| ☆受け入れ条件 | 「これを満たせば完成」と合意した条件。仕様やテストにする |
| ☆契約（コントラクト） | API の仕様を、作る側と使う側の約束として扱うこと |

## 自分で作ろう　`A01-CAP-001-H1`

**作るファイル：** `17-cap/day/spec/estimate.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:17-cap/day/spec/estimate.py -->
| 作るもの | すること |
|---|---|
| `estimate(a)` | `assumptions.json` の辞書から、次を計算して辞書で返す |
| `opens`・`calls` | 当日アプリを開く回数（会員 × 割合）と、API を呼ぶ回数（× 1 回の呼び出し） |
| `window_rps` | 売り始めの 10 分の、1 秒あたりの平均（小数 1 けた） |
| `peak_rps`・`servers` | いちばん混む 1 秒（× 倍率、切り上げ）と、台数（× 余裕 ÷ 1 台の力、切り上げ） |
| `error_budget_s` ほか | 12 時間で止まってよい秒数。`p99_ms`・`availability`・`stock`・`max_per_order`・`oversell`（0） |
| `python spec/estimate.py` で動かしたとき | `spec/nfr.json` に書き出す |
<!-- /design -->

```bash
python check.py A01-CAP-001-H1
python 17-cap/day/tools/run_estimate.py
```

## 自分で作ろう　`A01-CAP-001-H2`

**作るファイル：** `17-cap/day/spec/openapi.json`（OpenAPI 3.1 を JSON で）

<!-- design:17-cap/day/spec/openapi.json -->
| 作るもの | すること |
|---|---|
| 全体 | `openapi`（3.1.0）・`info`・`servers`（`http://127.0.0.1:8780`）・`components`・`paths` |
| `POST /orders`（`createOrder`） | ログインが要る。`Idempotency-Key` ヘッダーが必須。本文は `OrderRequest`（`sku`・`qty` 1〜5、ほかの項目は受け付けない）。201・400・401・409・429（Retry-After） |
| `GET /orders/{orderId}`（`getOrder`） | ログインが要る。200・401・404（他人の注文も 404） |
| `GET /stock/{sku}`（`getStock`） | `Stock`（`sku`・`level` は many・few・none）。200・404 |
| `components` | `securitySchemes.bearer`（http・bearer）。`OrderRequest`・`Order`・`Stock`・`Error`。4xx はすべて `Error` の形 |
<!-- /design -->

```bash
python check.py A01-CAP-001-H2
python 17-cap/day/tools/promises.py
python 17-cap/day/tools/promises.py review/ai_openapi.json
```

## 測ってみよう

![会員80万人の25%が開き、1回8回呼ぶと160万回。35%が10分に集まり、いちばん混む1秒は1,400件。余裕を見てサーバーは7台](img/design-estimate.svg)
<p class="fig-caption">平均ではなく、いちばん混む 1 秒で決める。</p>

![当日開く割合を15%から35%、いちばん混む1秒の倍率を1.0から3.0に変えると、要る台数は3台から17台まで動いた。いまの見積もりは7台](img/design-what-if.svg)
<p class="fig-caption">前提が少し変わるだけで、台数は大きく動く。</p>

![打ち合わせの約束9つのうち、AIが書いたAPIの案は2つしか書き表していなかった。直した仕様は9つすべてを書き表している](img/design-promises.svg)
<p class="fig-caption">形がそろっていても、約束が書かれているとは限らない。</p>

- 会員 80 万人の 25% が当日アプリを開くと 200,000 回。1 回 8 回呼ぶので、API の呼び出しは 160 万回
- その 35% が売り始めの 10 分に集まると、1 秒 933.3 件。いちばん混む 1 秒は 1.5 倍の 1,400 件
- 1 台 1 秒 300 件・余裕 1.3 倍なら、サーバーは 7 台。12 時間で 99.9% なら、止まってよいのは 43.2 秒
- 当日開く割合（15〜35%）と、混む 1 秒の倍率（1.0〜3.0）を変えると、台数は 3 台から 17 台まで動いた
- AI が書いた API の案は、約束 9 つのうち 2 つ（409・201）しか書き表していなかった。Idempotency-Key・429・5 袋までの上限・他人の注文の扱いがなかった

!!! question "考えてみよう　`A01-CAP-001-Q2`"

    - 台数が 3〜17 台と幅があるとき、何台を用意しますか。決める前に、何を確かめますか。
    - AI の案では、注文の本文に `user_id` があります。これの何が問題でしょう。

!!! info "現場では"

    見積もりは 1 つの数ではなく、前提と幅を一緒に示します。幅の大きい前提（混む 1 秒の倍率など）は、負荷試験や去年の記録で確かめ、オートスケールや待ち行列で吸収できるようにします。
    API の仕様は、作り始める前に OpenAPI で書き、レビューします。仕様からテストやクライアントのコードを作り、仕様と実装がずれないようにします（契約）。

## AIの仕事を確かめよう

```text
こもれびの日の注文 API の OpenAPI を書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 約束 | 打ち合わせの約束が、すべて仕様に書かれているか（`promises.py`） |
| 送り直し | Idempotency-Key のような、2 回送っても 1 回になる仕組みがあるか |
| 混雑 | 429 と Retry-After を返すと書いてあるか |
| 誰の注文か | 注文した人を、本文ではなくログインから決めているか |
| 失敗の形 | 失敗の応答が、同じ形（`Error`）にそろっているか |

## レビューしよう　`A01-CAP-001-R1`

AI の案：`17-cap/day/review/ai_openapi.json`（説明は `review/ai_openapi_note.md`）

- 打ち合わせのメモの約束と比べて、足りないところ・まちがっているところを 9 つ挙げ、直し方を書いてください。
- `promises.py` の結果と、自分の `openapi.json` を根拠にしてください。

## Claudeと答え合わせしよう

```text
A01-CAP-001-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 台数は、1 日の平均ではなく、いちばん混む 1 秒で決める
    - 見積もりは、前提と幅を一緒に示す。幅の大きい前提は確かめる
    - お客さまとの約束は、API の仕様（OpenAPI）に書き表してから作る
    - AI の仕様は、形がそろっていても約束が抜けていることがある。約束と 1 つずつ比べる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `peak_rps` が 1,400 にならない | 10 分を 600 秒にしているか。倍率をかけてから切り上げているか |
| `servers` が 1 台少ない | 余裕をかけてから割り、切り上げているか |
| ログインのヘッダーを書いたのに通らない | `Authorization` をパラメータに書いていないか。`securitySchemes` と `security` で書く |
| `promises.py` で 429 が × | 429 の応答の `headers` に `Retry-After` を書いているか |

!!! next "次のレベル"

    次は「注文の基盤を作る」です。この仕様どおりに、売りすぎず、送り直しに強い注文の API を作ります。50 人が同時に最後の 10 袋を買いに来ても、ちょうど 10 袋だけ売れることを確かめます。
