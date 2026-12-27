---
id: A01-WEB-002
title: HTTPキャッシュとCDN（メニューの画像が重い）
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
  curl: "8.14"
sources:
  - title: "RFC 9111：HTTP Caching"
    url: "https://www.rfc-editor.org/rfc/rfc9111"
  - title: "RFC 9110：HTTP Semantics（ETag・条件つきリクエスト・304）"
    url: "https://www.rfc-editor.org/rfc/rfc9110"
  - title: "RFC 5861：HTTP Cache-Control Extensions for Stale Content"
    url: "https://www.rfc-editor.org/rfc/rfc5861"
  - title: "RFC 8246：HTTP Immutable Responses"
    url: "https://www.rfc-editor.org/rfc/rfc8246"
  - title: "Cloudflare Docs：Default cache behavior"
    url: "https://developers.cloudflare.com/cache/concepts/default-cache-behavior/"
---

# HTTPキャッシュとCDN（メニューの画像が重い）

## このページでできるようになること

- `Cache-Control`・`ETag`・`Age`・`Vary` を読み、どのキャッシュが、どれだけのあいだ返事を使い回すかを説明できる
- CDN の入口（エッジ）のキャッシュを自分で作り、設定ごとに、速さ・本店の負荷・古さを測って比べられる
- 「何も書かない」「全部1年」のような設定で起きる事故を、測った値で説明し、パスごとの設定を書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/02-cache/tools/origin.py` | 最初からある。本店のサーバー（練習用）。メニュー・画像・会員の情報を返す |
| `06-web/02-cache/tools/edge.py` | 最初からある。CDN の入口のまね（あなたの `edgecache.py` を使う） |
| `06-web/02-cache/tools/stores.py` | 最初からある。たくさんの店のアプリのまね。速さと古さを測る |
| `06-web/02-cache/tools/peek.sh` | 最初からある。本物の CDN の返事のヘッダーを見る |
| `06-web/02-cache/policies/` | 最初からある。本店が付ける `Cache-Control` の設定 |
| `06-web/02-cache/review/` | 最初からある（`A01-WEB-002-R1`で調べる） |
| `06-web/02-cache/cachepolicy.py` | 自分で作る（`A01-WEB-002-H1`） |
| `06-web/02-cache/edgecache.py` | 自分で作る（`A01-WEB-002-H2`） |

## 案件の場面

!!! case "相談　メニューの画像が重い"

    **北村CTOより：**
    店のアプリでメニューを開くと、写真が出るまでに時間がかかる、と店長たちから言われています。本店のサーバーも、昼どきは苦しそうです。CDN を入れようと思います。

    **山田さんより：**
    CDN で全部を1年キャッシュすれば、いちばん速くなります。設定を作ったので、見てください。

## まずイメージをつかもう

!!! analogy "例えると"

    本店の厨房は遠い丘の上にあります。町のあちこちに、箱をしまっておく小屋（エッジ）を置きます。

    - 小屋に箱があれば、自転車ですぐ店に届く（HIT）
    - 箱に「◯日まで使ってよい」と書いておく（`max-age`）。期限が切れたら、本店に「まだ同じ中身？」と聞く（確かめ）。同じなら、箱はそのまま使える（304）
    - 「この箱は、毎回確かめてから使う」「この箱は小屋に置かない」という決まりも書ける

    **例えが合わないところ：** 本物の箱と違い、返事は何個でも写せます。1つの小屋が、町じゅうの店に同じ写しを配ります。だから、まちがって1人ぶんの返事をしまうと、ほかの人にも配ってしまいます。

![右上の丘に大きな建物があり、長い道でつながっている。手前には箱を並べた小屋がいくつもあり、自転車が箱を運んでいる。係の人が箱を確かめている](img/cache.webp)
<p class="fig-caption">近くの小屋にしまっておけば、遠い本店まで行かなくてよい。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| キャッシュ | 一度取ったものは手元に置き、次からそれを使う |
| HTTP のヘッダー | 返事に付ける「名前: 値」。キャッシュの決まりも、ヘッダーで伝える |
| ステータスコード | 200 は成功。304 は「前のままで変わっていない」 |
| CDN | 利用者の近くに置いた、たくさんの中継のサーバー |
| 古さと速さ | 長く使い回すほど速いが、古いものを見せてしまう |

### 返事を使い回してよいか

キャッシュは、返事をしまうとき、そして使うときに、決まりに従って判断します（RFC 9111）。

![店のアプリのリクエストに対し、エッジがしまってあるか、まだ新しいかを確かめ、HIT、MISS、REVALIDATED、EXPIREDのどれかで返す流れを示す図](img/cache-flow.svg)
<p class="fig-caption">「まだ新しい」なら本店に行かない。古ければ、本店に確かめる。</p>

| 決まり | 中身 |
|---|---|
| 新しさの長さ | 共有キャッシュ（CDN など）は `s-maxage`、なければ `max-age`、なければ `Expires` から `Date` を引いた秒。どれもなければ、経験則で決めてよい |
| 経験則 | `Last-Modified` があれば、そこからの時間の一部（RFC 9111 では、10%がよくある設定の例） |
| 年齢 | `Age`（途中のキャッシュにいた秒）＋行き帰りの時間＋しまってからの時間。`Date` から見た年齢のほうが大きければ、そちら |
| しまわない | `no-store`。共有キャッシュは `private` もしまわない。`Authorization` つきのリクエストの返事も、`public`・`s-maxage` などがなければしまわない |
| 毎回確かめる | `no-cache`：しまってよいが、使う前に必ず本店に確かめる |
| 確かめ方 | `ETag` を `If-None-Match` に入れて聞く。同じなら、本店は中身なしの `304` を返す。`W/` で始まる ETag は「弱い」もので、比べるときは `W/` を外す |
| 別々にしまう | `Vary: Accept-Encoding` なら、圧縮のしかたごとに別にしまう。`Vary: *` は使い回せない |

さらに、2つの拡張がよく使われます。

| 拡張 | 中身 |
|---|---|
| `stale-while-revalidate=秒`（RFC 5861） | 古くなっても、その秒数のあいだは古い返事を返してよい。裏で確かめる |
| `immutable`（RFC 8246） | 新しいあいだは中身が変わらない。再読み込みでも確かめに行かなくてよい |

!!! question "考えてみよう　`A01-WEB-002-Q1`"

    本店が、次の3つの返事を返しました。CDN（共有キャッシュ）と店のアプリ（自分だけのキャッシュ）は、それぞれ何秒、確かめずに使いますか。

    1. `Cache-Control: max-age=60, s-maxage=600`
    2. `Cache-Control` なし。`Date` は今日、`Last-Modified` は30日前
    3. `Cache-Control: private, max-age=300`

    `no-cache` と `no-store` は、どう違いますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>共有キャッシュ・自分だけのキャッシュ | CDN や途中の中継のように、たくさんの人に返すキャッシュ / ブラウザやアプリの中のキャッシュ |
| <span class="term-star">★</span>Cache-Control | 返事をしまってよいか、何秒使ってよいかを書くヘッダー |
| <span class="term-star">★</span>ETag・304 | 中身の目印 / 「中身は変わっていない」という、中身なしの返事 |
| <span class="term-star">★</span>CDN・エッジ | 世界中に置いた共有キャッシュ / 使う人に近い入口 |
| <span class="term-star">★</span>Vary | どのリクエストのヘッダーごとに、別々にしまうか |
| ☆パージ | CDN にしまった返事を消すこと |

## 自分で作ろう　`A01-WEB-002-H1`

**作るファイル：** `06-web/02-cache/cachepolicy.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 06-web/02-cache/cachepolicy.py
```

ヘッダーは `{名前: 値}` の辞書で受け取ります。名前の大文字・小文字は区別しません。

<!-- design:06-web/02-cache/cachepolicy.py -->
| 作るもの | すること |
|---|---|
| `h(headers, name)` | ヘッダーの値を返す（名前の大文字・小文字を区別しない）。なければ `None` |
| `parse_cc(value)` | `Cache-Control` を辞書に。`"public, max-age=60"` → `{"public": True, "max-age": "60"}`。名前は小文字、値の `"` は外す。`None` や空なら `{}` |
| `freshness_lifetime(headers, shared=True)` | 新しさの長さ（秒）。`shared` なら `s-maxage`、次に `max-age`、次に `Expires`−`Date`（読めない `Expires` は0）。どれもなければ（`Date`−`Last-Modified`）の10%（整数に切り捨て）。それもなければ0 |
| `current_age(headers, request_time, response_time, now)` | 年齢（秒）。見かけの年齢＝max(0, 受け取った時刻−`Date`)、直した年齢＝`Age`＋（受け取った時刻−送った時刻）。その大きいほう＋（`now`−受け取った時刻） |
| `storable(method, req_headers, status, resp_headers, shared=True)` | しまってよいか。`GET`・`HEAD` だけ。どちらかに `no-store` があれば不可。`shared` なら、`private` と、`Authorization` つき（返事に `public`・`s-maxage`・`must-revalidate` がない）は不可。状態コードが 200・203・204・206・300・301・308・404・405・410・414・501 か、`max-age`・`public`・`s-maxage`（`shared` のとき）・`Expires` のどれかがあれば可 |
| `needs_validation(resp_headers)` | `no-cache` があれば `True` |
| `vary_key(req_headers, resp_headers)` | `Vary` に書かれた名前（小文字、名前順）と、リクエストのその値（前後の空白を除く、なければ `""`）の組のタプル。`Vary` がなければ `()`、`*` があれば `None` |
| `conditional_headers(resp_headers)` | 確かめのリクエストのヘッダー：`ETag` があれば `If-None-Match`、`Last-Modified` があれば `If-Modified-Since` |
| `etag_match(a, b)` | 弱い比べ方。`W/` を外して同じなら `True`。どちらかが `None` なら `False` |
<!-- /design -->

```bash
python check.py A01-WEB-002-H1
```

チェックには、本物の CDN が返した `Cache-Control` も出てきます。

## 自分で作ろう　`A01-WEB-002-H2`

**作るファイル：** `06-web/02-cache/edgecache.py`（`cachepolicy.py` を使う）

<!-- design:06-web/02-cache/edgecache.py -->
| 作るもの | すること |
|---|---|
| `Edge(fetch, clock=time.time, shared=True)` | `fetch(path, headers)` は本店に聞き、`(状態コード, ヘッダー, 中身)` を返す。`stats` は `HIT`・`MISS`・`REVALIDATED`・`EXPIRED`・`STALE`・`BYPASS`・`origin_requests`・`origin_bytes` の数の辞書（最初は全部0） |
| `get(path, req_headers=None)` | `(状態コード, ヘッダー, 中身, 結果)` を返す。ヘッダーには `Age`（整数の文字列）と `X-Cache`（結果）を足す |
| しまってあって新しい | 年齢＜新しさの長さで、`no-cache` がなければ `HIT`。本店には行かない |
| 古いが、まだ返してよい | `stale-while-revalidate` の秒以内なら `STALE`。古いまま返し、取り直す予定に入れる |
| 確かめる | それ以外は、`conditional_headers` を足して本店に聞く。`304` なら、しまった中身のまま、ヘッダーを返事のもので上書きし、受け取った時刻を新しくして `REVALIDATED`。`200` なら入れかえて `EXPIRED` |
| しまっていない | 本店から取って `MISS` |
| しまえない | `storable` が `False` か、`vary_key` が `None` なら、しまわずに返して `BYPASS` |
| `Vary` | 同じパスでも、`vary_key` が違えば別にしまう |
| `refresh()` | `STALE` で返したものを本店から取り直す（確かめのヘッダーを付ける）。取り直した数を返す |
| `purge(path)` | そのパスを消す。あれば `True` |
<!-- /design -->

```bash
python check.py A01-WEB-002-H2
```

できたら、コンテナの中で、本店とエッジを動かして、ヘッダーを見ます。

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/06-web/02-cache
python3 tools/origin.py 9000 policies/maxage.json &
python3 tools/edge.py 8000 9000 &
curl -s -D- -o /dev/null localhost:8000/menu.json
curl -s -D- -o /dev/null localhost:8000/menu.json
```

1回目は `X-Cache: MISS`、2回目は `HIT` です。6秒待ってからもう一度取ると、どうなるでしょうか。

## 測ってみよう

20店が、2秒ごとにメニュー（JSON）と写真10枚を取りに来る、を30秒続けました。本店は、毎回100ミリ秒待ってから返します（遠い場所のつもり）。メニューの版は10秒ごとに上がります。

```bash
python3 tools/origin.py 9000 policies/maxage.json --delay 100 --period 10 &
python3 tools/edge.py 8000 9000 &
python3 tools/stores.py 8000 9000 20 30
```

![5つの設定の比較。店の待ち時間は、エッジなしとno-cacheで約100ミリ秒、ほかは0.9ミリ秒。本店が送った量は185MB、0.6MB、約4.5MB。何も書かないと古いメニューが70%](img/cache-policies.svg)
<p class="fig-caption">速さ・本店の負荷・古さは、設定しだいで大きく変わる。</p>

| 設定 | 店が待った時間（p50） | 本店へのリクエスト | 本店が送ったバイト | 古いメニューを受け取った割合 |
|---|---|---|---|---|
| エッジなし | 103ミリ秒 | 3301 | 185 MB | 0% |
| 何も書かない（`none.json`） | 0.9ミリ秒 | 74 | 4.4 MB | 70%（最大21秒遅れ） |
| `no-cache`（`nocache.json`） | 105ミリ秒 | 3301（うち304が3285） | 0.6 MB | 0% |
| メニュー5秒・写真1日（`maxage.json`） | 0.9ミリ秒 | 86 | 4.6 MB | 11%（最大1.0秒遅れ） |
| ＋`stale-while-revalidate`・版の名前（`swr.json`） | 0.9ミリ秒 | 88 | 4.5 MB | 7%（最大0.7秒遅れ） |

- **何も書かないと、キャッシュされる。** `Cache-Control` がなくても、`Last-Modified` が30日前なので、経験則で3日新しいとみなされました。メニューは、新しい版が出ても、最後まで最初の版が返り続けました
- **`no-cache` は速くならないが、本店の負担は減る。** 毎回本店に確かめるので、待ち時間はエッジなしと同じです。ただ、ほとんどが中身なしの304なので、送るバイトは300分の1になりました
- メニュー5秒では、古いメニューが返ったのは最大1.0秒でした。取り直す時刻と、版が変わる時刻の関係しだいで、最大5秒まで遅れることがありえます
- どの設定でも、最初の数秒に MISS が70以上ありました。写真は11種類しかないのに、20店がほぼ同時に来て、しまう前の MISS が重なったためです

### 会員の情報がもれる

山田さんの設定（全部を1年、`public`）で、3人が順に `/api/me`（自分の会員の情報）を取りました。

| 取った人 | 返ってきた人の名前 | X-Cache |
|---|---|---|
| yamada | yamada | MISS |
| kitamura | **yamada** | HIT |
| sato | **yamada** | HIT |

北村さんと佐藤さんに、山田さんの会員の情報が返りました。`/api/me` を `private, no-store` にすると、どちらも `BYPASS` になり、自分の情報が返りました。

### 本物の CDN の返事を読む

```bash
sh tools/peek.sh https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js
```

![本物のCDNの返事のヘッダー。1年新しくて変わらないこと、弱いETag、Varyで圧縮ごとに分けること、Ageがしまってから約21日で3秒後に3増えたこと、いくつかのキャッシュを通っていることを示す図](img/cache-headers.svg)
<p class="fig-caption">版の番号が URL に入っているので、1年・変わらないと言い切れる。</p>

`jquery@3.7.1` のように、版の番号が URL に入っています。中身を変えるときは URL が変わるので、古いものを1年しまっておいても困りません。

!!! question "考えてみよう　`A01-WEB-002-Q2`"

    - `no-cache` は、店の待ち時間がエッジなしと同じでした。それでも、本店が送ったバイトが大きく減ったのはなぜですか。どんな物に向いていますか。
    - 最初の数秒に、MISS が重なりました。本店が遠いほど、また店が多いほど、何が起きますか。エッジで、どう防げるでしょうか。

!!! info "現場では"

    パスごとに決めます。中身が変わるたびに URL が変わるもの（ファイル名に版やハッシュを入れた画像・JS・CSS）は、1年・`immutable`。HTML やメニューのように同じ URL で中身が変わるものは、短い `max-age` か `no-cache` に、`ETag` を付けます。人ごとに違うものは `private, no-store` です。
    CDN の初期の動きも確かめます。たとえば Cloudflare の説明では、標準では HTML や JSON をキャッシュせず、ファイルの拡張子で決めます。CDN ごとに違うので、`curl -I` でヘッダーを見て確かめます。

## AIの仕事を確かめよう

```text
メニューの写真が重いので、CDN でキャッシュしたいです。Cache-Control をどう設定すればよいですか。
```

| 確かめること | どう確かめるか |
|---|---|
| パスごとに分けているか | 「全部1年」ではなく、変わるもの・変わらないもの・人ごとのもので分けているか |
| 古いものが残る問題に触れているか | 長くしまうなら、URL に版を入れる、パージする、の話があるか。ブラウザにしまったものは CDN のパージでは消えないことまで言っているか |
| 人ごとのものを守っているか | ログインした人の情報に `private` か `no-store` を付けているか |
| 実際に | 言われた設定を `policies/` に JSON で書き、`tools/stores.py` で、速さ・本店の負荷・古さを測る |

## レビューしよう　`A01-WEB-002-R1`

山田さんの設定：`06-web/02-cache/review/policy_yamada.json`

- この設定で、メニュー・写真・会員の情報には、それぞれ何が起きますか。測った値を使って説明してください。
- 1年キャッシュしたメニューを、あとから直したくなったら、どうしますか。CDN と店のアプリのキャッシュで、違いはありますか。
- 直した設定を、`policies/` と同じ形の JSON で書いてください。

## Claudeと答え合わせしよう

```text
A01-WEB-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 何も書かなくてもキャッシュされることがある。`Cache-Control` は、パスごとに必ず書く
    - 変わらないものは URL に版を入れて1年・`immutable`。変わるものは短く、`ETag` で確かめる。人ごとのものは `private, no-store`
    - `no-cache` は「しまわない」ではなく「毎回確かめる」。速さより、古さを防ぐためのもの
    - 設定は、ヘッダーを読んで、測って確かめる（`X-Cache`・`Age`）

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| ヘッダーが見つからない | 名前の大文字・小文字を区別していないか。`h()` を使っているか |
| 年齢がマイナスや大きすぎる | 時刻の単位（秒）と、`Date` を時刻に直す処理（`email.utils.parsedate_to_datetime`）を確かめる |
| 304 のあと、中身が空になる | 304 には中身がない。しまってある中身を返し、ヘッダーだけ上書きする |
| `Vary` があるのに、ほかの人のものが返る | 同じパスの中で、`vary_key` ごとに別にしまっているか |
| ずっと MISS | `storable` が `False` になっていないか。本店の `Cache-Control` を `curl -I` で見る |
| ポートが使われていると言われる | 前に動かした `origin.py`・`edge.py` が残っている。`kill %1 %2` で止める |

!!! next "次のレベル"

    次のレッスンでは、店のアプリの古い版と新しい版が同時に使われても壊れない、API の設計を考えます。
