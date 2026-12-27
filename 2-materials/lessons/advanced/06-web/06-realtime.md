---
id: A01-WEB-006
title: リアルタイム通信（WebSocketとSSE）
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
sources:
  - title: "RFC 6455：The WebSocket Protocol"
    url: "https://www.rfc-editor.org/rfc/rfc6455"
  - title: "HTML Living Standard：Server-sent events"
    url: "https://html.spec.whatwg.org/multipage/server-sent-events.html"
  - title: "MDN：EventSource"
    url: "https://developer.mozilla.org/en-US/docs/Web/API/EventSource"
  - title: "RFC 8441：Bootstrapping WebSockets with HTTP/2"
    url: "https://www.rfc-editor.org/rfc/rfc8441"
---

# リアルタイム通信（WebSocketとSSE）

## このページでできるようになること

- ポーリング・ロングポーリング・SSE・WebSocket の違いを、遅れとリクエストの数で説明できる
- WebSocket の握手とフレーム、SSE の書き方と読み方を、決まり（RFC 6455・HTML）どおりに作れる
- 切れる回線や、ためこむ中継があっても、知らせを取りこぼさない作りを選べる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/06-realtime/tools/order_hub.py` | 最初からある。注文の状況を知らせる本店のサーバー（あなたの `wsframe.py` と `sse.py` を使う） |
| `06-web/06-realtime/tools/stores.py` | 最初からある。店のまね。遅れ・取りこぼし・リクエストの数を測る |
| `06-web/06-realtime/tools/proxy.py` | 最初からある。中継のまね。決まった間隔で切る・返事をためこむ |
| `06-web/06-realtime/review/plan.md` | 最初からある（`A01-WEB-006-R1`で調べる） |
| `06-web/06-realtime/wsframe.py` | 自分で作る（`A01-WEB-006-H1`） |
| `06-web/06-realtime/sse.py` | 自分で作る（`A01-WEB-006-H2`） |

## 案件の場面

!!! case "相談　注文の状況を、すぐ店に"

    **北村CTOより：**
    店のタブレットが1秒ごとに本店へ「新しい注文はある？」と聞きに来ます。500店あるので、本店のサーバーが重いです。それなのに、知らせは最大1秒遅れます。

    **山田さんより：**
    新しい画面に変えるので、計画を書きました。WebSocket にすれば、全部うまくいくと思います。

## まずイメージをつかもう

!!! analogy "例えると"

    厨房（本店）の様子を、カウンター（店）に伝えるやり方です。

    - ポーリング：店員が何度も厨房まで聞きに行く。何もなくても行く
    - SSE：厨房からカウンターへ、筒（エアシューター）で入れ物が流れてくる。向きは厨房から店だけ
    - WebSocket：糸電話。どちらからも話せる

    **例えが合わないところ：** 本当の回線は、途中に中継があり、急に切れたり、返事をためこんだりします。筒や糸が切れたあと、どこまで届いていたかは、別に決めておかないと分かりません。

![左では、店員が何度も厨房の入口へ歩いて聞きに行き、床に足あとが残っている。真ん中では、厨房から筒が伸び、中を小さな入れ物が流れてくる。右では、厨房の人と店員が糸電話で話している](img/realtime.webp)
<p class="fig-caption">聞きに行くか、流してもらうか、話し続けるか。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| HTTP の頼みと返事 | ふつうの HTTP では、ブラウザの頼みに返すだけ |
| TCP の接続 | 一度つなぐと、そのまま何度もやり取りできる |
| プロキシ | 間に入って中継するサーバー。返事をためてから渡すことがある |
| 接続が切れる | スマホの回線は、トンネルや乗りかえで切れることがある |
| イベント | 「注文ができた」のような、起きたことの知らせ |

### 4つのやり方

![ポーリング、ロングポーリング、SSE、WebSocketの4つのやり方で、知らせが出た時刻と、店と本店のやり取りの時刻を、時間の線の上に並べた図](img/realtime-ways.svg)
<p class="fig-caption">ポーリングは来ていなくても聞き、知らせは次に聞くまで待つ。</p>

| やり方 | しくみ | 向き | 気をつけること |
|---|---|---|---|
| ポーリング | 決まった間隔で、ふつうの HTTP で聞く | 店 → 本店 | 間隔の分だけ遅れる。来ていなくてもリクエストが来る |
| ロングポーリング | 新しい知らせが出るまで、返事を待たせる | 店 → 本店 | 知らせのたびに聞き直す |
| SSE | 1本の返事（`text/event-stream`）を流し続ける | 本店 → 店 | つなぎ直しと続きの番号（`Last-Event-ID`）が決まりにある |
| WebSocket | HTTP で握手し、そのあと両方向にフレームを送る | 両方向 | つなぎ直しも続きも、自分で作る |

### SSE の書き方

1つのイベントは、`名前: 値` の行を並べ、空の行で終わります（HTML Living Standard）。

```text
event: status
id: 42
data: {"order":"A123","status":"できあがり"}

: これはコメント（生きているかの確かめに使える）
```

| 決まり | 中身 |
|---|---|
| `data` | 値に改行（LF）を足して、たまった中身につなぐ。出すとき、最後の LF を取る |
| `event` | イベントの種類。ないときは `message` |
| `id` | 最後のイベントの番号。NULL を含むときは無視。つなぎ直すとき、ブラウザが `Last-Event-ID` で送る |
| `retry` | つなぎ直すまでの時間（ミリ秒）。数字だけのときに使う |
| `:` で始まる行 | 無視する（コメント） |
| コロンのあとの空白 | 1つだけ取る。名前は大文字・小文字を区別する |
| 行の終わり | CRLF・LF・CR のどれでもよい |

決まりには、古い中継が短い時間で接続を切ることがあるので、15秒くらいごとにコメントの行を送るとよい、とも書かれています。

### WebSocket の握手とフレーム

![WebSocketの握手でSec-WebSocket-KeyからSec-WebSocket-Acceptを作る流れと、FIN、RSV、opcode、MASK、長さ、マスクの鍵、中身の並びを示す図](img/realtime-frame.svg)
<p class="fig-caption">握手は HTTP。そのあとは、2バイトの頭とマスクと中身のフレームが行き来する。</p>

| 決まり（RFC 6455） | 中身 |
|---|---|
| 握手 | `Sec-WebSocket-Key` に決まった GUID をつなぎ、SHA-1 を base64 にしたものを `Sec-WebSocket-Accept` で返す |
| opcode | 0 続き・1 テキスト・2 バイナリ・8 close・9 ping・A pong |
| 長さ | 0〜125 はそのまま。126 なら次の2バイト、127 なら次の8バイト（最上位ビットは0） |
| マスク | クライアントは全部のフレームをマスクする。サーバーはマスクしない。マスクのないフレームを受けたら、サーバーは接続を閉じる |
| 制御フレーム | close・ping・pong は125バイトまで。分けてはいけない |
| close の中身 | 先頭2バイトが理由の番号（1000 ふつうの終わり・1001 去る・1002 決まりの違反・1009 大きすぎる） |

### 接続の数

| 場面 | 中身 |
|---|---|
| HTTP/1.1 の SSE | MDN によると、ブラウザとドメインの組ごとに、開ける接続は6本まで。タブを多く開くと足りなくなる |
| HTTP/2 | 1本の接続に、たくさんのストリームを通せる（数はサーバーとクライアントで決める） |
| WebSocket と HTTP/2 | RFC 8441 で、HTTP/2 のストリームの上に WebSocket を通せる（拡張された CONNECT） |

!!! question "考えてみよう　`A01-WEB-006-Q1`"

    - 店の画面は、本店からの知らせを受け取るだけです。SSE と WebSocket のどちらを選びますか。理由も書いてください。
    - WebSocket で、クライアントのフレームだけマスクする決まりになっているのは、なぜだと思いますか（ヒント：途中にある古い中継やキャッシュ）。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ポーリング・ロングポーリング | 決まった間隔で聞くこと / 知らせが出るまで返事を待たせること |
| <span class="term-star">★</span>SSE（Server-Sent Events） | 1本の HTTP の返事で、サーバーからイベントを流し続けるしくみ |
| <span class="term-star">★</span>WebSocket | HTTP で握手したあと、両方向にフレームを送り合うしくみ |
| <span class="term-star">★</span>Last-Event-ID | SSE でつなぎ直すとき、最後に受け取った番号を伝えるヘッダー |
| ☆ハートビート | 接続が生きているかを、決まった間隔で確かめること（ping・コメントの行） |
| ☆マスク | WebSocket で、クライアントが中身を4バイトの鍵で XOR すること |

## 自分で作ろう　`A01-WEB-006-H1`

**作るファイル：** `06-web/06-realtime/wsframe.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 06-web/06-realtime/wsframe.py
```

<!-- design:06-web/06-realtime/wsframe.py -->
| 作るもの | すること |
|---|---|
| `GUID`・`CONT`・`TEXT`・`BINARY`・`CLOSE`・`PING`・`PONG` | 決まった GUID の文字列 / opcode の数（0・1・2・8・9・0xA） |
| `ProtocolError` | `ValueError` を継いだ例外 |
| `accept_key(key)` | `Sec-WebSocket-Accept` の値 |
| `mask(data, key)` | 4バイトの鍵で、1バイトずつ XOR する |
| `encode_frame(opcode, payload, mask_key=None, fin=True)` | フレームのバイト列。`payload` が文字列なら UTF-8 に。`mask_key` を渡せばマスクする。制御フレームが125バイトを超える、または `fin` でなければ `ProtocolError` |
| `client_frame(opcode, payload)` | ランダムな鍵でマスクしたフレーム |
| `decode_frame(buf, require_mask=False)` | `buf` の先頭のフレームを読み、`({"fin", "opcode", "masked", "payload"}, 使ったバイト数)`。足りなければ `None`。RSV が立っている・知らない opcode・制御フレームの決まりの違反・64ビットの長さの最上位ビット・（`require_mask` なのに）マスクがない、は `ProtocolError` |
| `close_payload(code, reason="")`・`parse_close(payload)` | close の中身を作る / `(番号, 理由)` に読む。空なら `(None, "")`、1バイトなら `ProtocolError` |
<!-- /design -->

```bash
python check.py A01-WEB-006-H1
```

チェックは、RFC 6455 の 1.3 節（握手）と 5.7 節（フレーム）の例の値を使います。

## 自分で作ろう　`A01-WEB-006-H2`

**作るファイル：** `06-web/06-realtime/sse.py`

<!-- design:06-web/06-realtime/sse.py -->
| 作るもの | すること |
|---|---|
| `format_event(data, event=None, id=None, retry=None)` | イベントの文字列。`data` の改行ごとに、`data:` と空白で始まる行に分け、最後に空の行 |
| `comment(text="")` | コロンと空白で始まるコメントの行 |
| `SSEParser()` | `last_id`（文字列、最初は空）と `retry`（最初は `None`）を持つ |
| `feed(text)` | 届いた文字列を入れ、そろったイベント `{"type", "data", "id"}` のリストを返す。上の表の決まりで読む。行の途中や、CR と LF のあいだで区切られて届いても読める |
<!-- /design -->

```bash
python check.py A01-WEB-006-H2
```

## 測ってみよう

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/06-web/06-realtime
python3 tools/order_hub.py 9000 &                          # 1秒に約2件、状況が変わる
python3 tools/stores.py 9000 poll 50 20 --interval 2       # 50店・20秒・2秒ごとに聞く
python3 tools/stores.py 9000 sse 50 20
python3 tools/proxy.py 8001 9000 --cut 4 &                 # 4秒ごとに切れる中継
python3 tools/stores.py 8001 sse 50 20 --no-resume         # 続きの番号を送らない
python3 tools/proxy.py 8002 9000 --buffer 2048 &           # ためこむ中継
python3 tools/stores.py 8002 sse 10 30
```

![届くまでの真ん中は、ポーリング1310ミリ秒、SSE2.3ミリ秒。リクエストはポーリング500、SSE50。切れたとき、続きから受け取れば取りこぼし0](img/realtime-results.svg)
<p class="fig-caption">流し続けるやり方は、速くてリクエストも少ない。でも、切れたときの続きが決め手。</p>

| 試したこと（50店・20秒） | 結果 |
|---|---|
| ポーリング（2秒ごと） | 届くまで真ん中1310ミリ秒、最大2.0秒。リクエスト500 |
| ロングポーリング | 真ん中13ミリ秒。でも、知らせのたびに聞き直すので、リクエスト2351 |
| SSE・WebSocket | 真ん中2〜3ミリ秒。リクエストは店の数（50）だけ |
| 4秒ごとに切れる。続きの番号を送る | 取りこぼし0。つなぎ直すあいだ、遅れは最大約1秒 |
| 4秒ごとに切れる。今から受け取る | SSE で350件、WebSocket で200件を取りこぼした（延べ） |
| ためこむ中継（2048バイト） | SSE で真ん中3.9秒、最大10.4秒遅れた。WebSocket も真ん中5.5秒 |

- SSE は、決まりに `id` と `Last-Event-ID` があり、ブラウザが自動でつなぎ直します。サーバーが続きから送れば、取りこぼしません
- WebSocket には、つなぎ直しも続きの番号もありません。ここでは `?since=番号` を自分で決めて送りました
- ためこむ中継の後ろでは、どのやり方でも遅れます。中継の設定で、この道だけ、ためこみを止めます

!!! question "考えてみよう　`A01-WEB-006-Q2`"

    - 本店のサーバーを入れ替えると、500店の接続が同時に切れます。全部の店が1秒後に、いっせいにつなぎ直すと、何が起きますか。どう防ぎますか。
    - つないでいる店の数が増えると、サーバーでは何が足りなくなりますか。ポーリングと比べてください。

!!! info "現場では"

    つなぎっぱなしの接続は、サーバーのメモリやファイルの数を使い続けます。サーバーを入れ替えると全部が切れるので、つなぎ直す時間をばらし、続きから送れるように、知らせを番号つきでしばらく残します。
    知らせを受けるだけなら SSE が手軽です。チャットのように両方向に送るなら WebSocket を選び、つなぎ直し・続き・ハートビートを作ります。

## AIの仕事を確かめよう

```text
店のタブレットに、注文の状況をリアルタイムで出したいです。WebSocket のサーバーとクライアントを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| つなぎ直すか | 切れたら、待ち時間をばらしてつなぎ直すか |
| 続きから受け取れるか | 最後に受け取った番号を送り、サーバーがその続きから送るか |
| 生きているかの確かめ | ping／pong か、決まった間隔の何かを送っているか |
| 実際に | `tools/proxy.py --cut 4` の後ろで動かし、`stores.py` と同じように取りこぼしを数える |

## レビューしよう　`A01-WEB-006-R1`

山田さんの計画：`06-web/06-realtime/review/plan.md`

- 計画の1つずつについて、何が起きるかを、測った結果と決まり（RFC 6455・HTML・MDN）を使って説明してください。
- 直した計画を書いてください。SSE と WebSocket のどちらにするかも決めてください。

## Claudeと答え合わせしよう

```text
A01-WEB-006-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ポーリングは間隔の分だけ遅れ、来ていなくてもリクエストが来る。流し続けるやり方は、速くてリクエストも少ない
    - 受け取るだけなら SSE。決まりに、つなぎ直しと続きの番号がある
    - WebSocket は両方向。つなぎ直し・続き・ハートビートは自分で作る
    - 途中の中継は、切ったり、ためこんだりする。続きから送る作りと、中継の設定が要る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `Sec-WebSocket-Accept` が合わない | キーを base64 から戻していないか。キーの文字列のまま GUID をつなぐ |
| 126 バイト以上で読めない | 長さが126なら次の2バイト、127なら次の8バイト。ビッグエンディアン |
| SSE で日本語が化ける | バイトの途中で区切られて届く。`codecs` の増分デコーダーで文字に戻してから読む |
| SSE のイベントが出てこない | 最後に空の行（`\n\n`）があるか。中継がためこんでいないか |
| つなぎ直すと同じ知らせが2回出る | 続きの番号より新しいものだけ送っているか。受け取る側も番号で重なりを捨てる |

!!! next "次のレベル"

    この章では、このあと、ブラウザの中で起きること（表示の速さ）と、画面を通したテスト（E2E）を扱います。
