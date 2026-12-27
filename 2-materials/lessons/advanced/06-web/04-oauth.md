---
id: A01-WEB-004
title: OAuth 2.0とOpenID Connect（会員のログインを外に任せる）
level: 上級
area: Web
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  docker: "29"
  openssl: "3.5"
sources:
  - title: "RFC 6749：The OAuth 2.0 Authorization Framework"
    url: "https://www.rfc-editor.org/rfc/rfc6749"
  - title: "RFC 7636：Proof Key for Code Exchange（PKCE）"
    url: "https://www.rfc-editor.org/rfc/rfc7636"
  - title: "RFC 9700：Best Current Practice for OAuth 2.0 Security"
    url: "https://www.rfc-editor.org/rfc/rfc9700"
  - title: "OpenID Connect Core 1.0"
    url: "https://openid.net/specs/openid-connect-core-1_0.html"
  - title: "RFC 8725：JSON Web Token Best Current Practices"
    url: "https://www.rfc-editor.org/rfc/rfc8725"
  - title: "RFC 7009：OAuth 2.0 Token Revocation"
    url: "https://www.rfc-editor.org/rfc/rfc7009"
  - title: "RFC 8017：PKCS #1 v2.2（RSASSA-PKCS1-v1_5）"
    url: "https://www.rfc-editor.org/rfc/rfc8017"
---

# OAuth 2.0とOpenID Connect（会員のログインを外に任せる）

## このページでできるようになること

- 認可コードフローと PKCE を、アプリ側で作り、行き来するメッセージを1つずつ説明できる
- ID トークン（JWT）の署名を、標準ライブラリだけで確かめ、中身（iss・aud・exp・nonce）を判定できる
- code の盗み出し・ログインのすり替え・リフレッシュトークンの盗難・にせのトークンを試し、どの守りが何を止めるかを示せる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/04-oauth/tools/idp.py` | 最初からある。練習用のログインのサービス。鍵は起動のたびにメモリの中だけで作る |
| `06-web/04-oauth/tools/flow.py` | 最初からある。ログインを最初から最後まで進め、行き来したメッセージを見せる |
| `06-web/04-oauth/tools/attack.py` | 最初からある。練習用のサービスに、よく知られた攻撃を試す |
| `06-web/04-oauth/review/` | 最初からある（`A01-WEB-004-R1`で調べる） |
| `06-web/04-oauth/oauthclient.py` | 自分で作る（`A01-WEB-004-H1`） |
| `06-web/04-oauth/idtoken.py` | 自分で作る（`A01-WEB-004-H2`） |

!!! warning "攻撃を試すのは、練習用のサービスだけ"

    `attack.py` は、自分のコンピュータで動かした `idp.py` にだけ使います。ほかの人のサービスに試してはいけません。

## 案件の場面

!!! case "相談　会員のログインを外に任せる"

    **北村CTOより：**
    会員サイトと店のアプリに、ログインをつけます。パスワードを自分たちで預かるのは怖いので、外のログインのサービス（OpenID Connect）に任せたいです。

    **山田さんより：**
    設計を書きました。速くて、店の人が何度もログインしなくてよい作りにしました。

## まずイメージをつかもう

!!! analogy "例えると"

    ホテルの受付（ログインのサービス）は、本人を確かめてから、部屋のカードの鍵（アクセストークン）を渡します。

    - 客は、身分証（パスワード）を部屋に見せない。見せるのは受付だけ
    - カードは「この部屋（aud）」「この日まで（exp）」だけ開く。ほかの部屋では赤い明かりがつく
    - 受付は「この人は◯◯さんです」という、受付の判子つきの紙（ID トークン）もくれる。判子（署名）を確かめれば、紙が書きかえられていないとわかる

    **例えが合わないところ：** カードの鍵と違い、トークンは文字列なので、盗まれると簡単に写されます。だから、盗まれにくい渡し方（PKCE）、短い期限、使い回しの検知が必要です。

![右の受付で、係の人が客にカードの鍵を渡している。左では客がカードで扉を開け、緑の明かりがついている。真ん中では、帽子の人が別のカードを当て、赤い明かりがついている](img/oauth.webp)
<p class="fig-caption">身分証は受付でだけ見せ、部屋はカードで開ける。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 認証と認可 | 認証は「だれか」を確かめる。認可は「何をしてよいか」を決める |
| リダイレクト | 返事で、ブラウザに別の URL へ行かせる（302 と Location） |
| ハッシュ | 中身から計算する決まった長さの値。元には戻せない |
| デジタル署名 | 付けるのは秘密の鍵。確かめるのは公開鍵 |
| Base64URL | バイトを、URL に書ける文字だけで表す方法 |

### 認可コードフローと PKCE

![ブラウザ、会員サイト、ログインのサービス、本店のAPIのあいだの認可コードフロー。codeとverifierを裏の通信で送ってトークンを受け取り、確かめてからAPIを使う流れの図](img/oauth-flow.svg)
<p class="fig-caption">ブラウザを通るのは code だけ。トークンは、アプリとログインのサービスの裏の通信で受け取る。</p>

| 言葉 | 中身 |
|---|---|
| `code_verifier` | アプリが毎回作る、43〜128文字のランダムな文字列（英数字と `-` `.` `_` `~`） |
| `code_challenge` | `BASE64URL(SHA256(verifier))`（S256）。最初にブラウザ経由で送る |
| `state` | 毎回作るランダムな文字列。戻ってきたとき、自分が始めたログインかを確かめる |
| `nonce` | 毎回作るランダムな文字列。ID トークンに入って戻り、使い回しを見つける |

code と verifier が合わないとき、ログインのサービスは `invalid_grant` を返します（RFC 7636）。RFC 9700 では、公開クライアント（スマホのアプリやブラウザの中のアプリ）は PKCE を必ず使い、ほかのアプリにも勧めています。戻り先の URL は、完全に一致するかで比べます。トークンを直接 URL に入れて返す「インプリシット」は、使うべきでない（SHOULD NOT）とされています。

### ID トークン（JWT）

![IDトークンがヘッダー、中身、署名の3つの部分を点でつないだものであることと、それぞれの中身を示す図](img/oauth-jwt.svg)
<p class="fig-caption">中身は誰でも読める。信じてよいかは、署名と中身の確かめで決まる。</p>

RS256 の署名は、RSA の公開鍵 `(n, e)` で次のように確かめます（RFC 8017 の RSASSA-PKCS1-v1_5）。

1. 署名を数 `s` にして、`m = s^e mod n` を計算し、鍵と同じ長さ（2048ビットなら256バイト）のバイト列に戻す
2. 作るべきバイト列 `00 01 FF…FF 00` ＋ `T` と同じかを比べる。`T` は、SHA-256 を表す決まったバイト列 `3031300d060960864801650304020105000420` のあとに、「ヘッダー.中身」の SHA-256 を続けたもの

そのあと、中身を確かめます（OpenID Connect Core）。

| 確かめること | なぜ |
|---|---|
| `alg` が、決めたもの（RS256）か | `none` や、公開鍵を HMAC の鍵に使う `HS256` にすり替える攻撃がある（RFC 8725） |
| `iss` がログインのサービスと完全に同じか | ほかの発行者のトークンを受け付けない |
| `aud` に自分のアプリが入っているか | ほかのアプリのために出されたトークンを受け付けない |
| `exp`・`iat` | 期限切れ・未来の日付を受け付けない（時計のずれは少しだけ許す） |
| `nonce` が、自分がログインを始めたときの値か | 前のログインのトークンの使い回しを見つける |

!!! question "考えてみよう　`A01-WEB-004-Q1`"

    - code は、ブラウザの URL を通ります。それでも、code を盗んだ人がトークンを得られないのはなぜですか。verifier と challenge の、通る道の違いから説明してください。
    - トークンを直接 URL で返す（インプリシット）と、どこからもれる心配がありますか。
    - ID トークンの真ん中を base64 で読んで `sub` を使うだけだと、何が起きますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>OAuth 2.0・OpenID Connect | 「何をしてよいか」をトークンで渡すしくみ / その上で「誰か」を ID トークンで伝えるしくみ |
| <span class="term-star">★</span>認可コードフロー・PKCE | code をブラウザで受け取り、裏の通信でトークンに換える流れ / code を盗まれても換えられないようにする仕組み |
| <span class="term-star">★</span>アクセストークン・リフレッシュトークン | API を使うための短い期限のトークン / アクセストークンを取り直すためのトークン |
| <span class="term-star">★</span>ID トークン・JWT | 「誰がログインしたか」を伝える、署名つきの JSON / その形式 |
| <span class="term-star">★</span>state・nonce | 自分が始めたログインかを確かめる値 / ID トークンの使い回しを見つける値 |
| ☆リフレッシュトークンの入れかえ | 使うたびに新しいものに換え、古いものが使われたら盗まれたとみなす |

## 自分で作ろう　`A01-WEB-004-H1`

**作るファイル：** `06-web/04-oauth/oauthclient.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 06-web/04-oauth/oauthclient.py
```

<!-- design:06-web/04-oauth/oauthclient.py -->
| 作るもの | すること |
|---|---|
| `b64url(data)` | バイト列を base64url にし、末尾の `=` を外す |
| `make_verifier(nbytes=32)` | `secrets` で `nbytes` バイトのランダムなバイト列を作り、`b64url` にする（32なら43文字） |
| `challenge(verifier)` | `b64url(SHA256(verifier の ASCII))`。verifier が、英数字と `-` `.` `_` `~` の43〜128文字でなければ `ValueError` |
| `authorize_url(endpoint, client_id, redirect_uri, scope, state, nonce, code_challenge)` | `endpoint?` のあとに、`response_type=code`・`client_id`・`redirect_uri`・`scope`・`state`・`nonce`・`code_challenge`・`code_challenge_method=S256` を `urlencode` でつなぐ |
| `parse_callback(url, expected_state)` | 戻ってきた URL の `code` を返す。`error` があれば `PermissionError`（メッセージに error の値）。`expected_state` が空か、`state` が違うか、`code` がなければ `ValueError` |
| `token_request(code, redirect_uri, client_id, verifier)` | トークンのリクエストの辞書：`grant_type=authorization_code`・`code`・`redirect_uri`・`client_id`・`code_verifier` |
| `refresh_request(refresh_token, client_id)` | `grant_type=refresh_token`・`refresh_token`・`client_id` の辞書 |
<!-- /design -->

```bash
python check.py A01-WEB-004-H1
```

## 自分で作ろう　`A01-WEB-004-H2`

**作るファイル：** `06-web/04-oauth/idtoken.py`

<!-- design:06-web/04-oauth/idtoken.py -->
| 作るもの | すること |
|---|---|
| `InvalidToken` | `ValueError` を継いだ例外 |
| `b64url_decode(s)` | 足りない `=` を補って base64url を読む（文字列でもバイト列でも） |
| `jwk_to_key(jwk)` | JWK の `n`・`e` を整数にして `(n, e)`。`kty` が `RSA` でなければ `InvalidToken` |
| `rs256_verify(n, e, signing_input, signature)` | 上の手順で確かめて `True`・`False`。署名の長さが鍵の長さと違う、`s >= n` なら `False`。最後の比較は `hmac.compare_digest` で |
| `decode(token)` | `(ヘッダー, 中身, 署名する部分のバイト列, 署名のバイト列)`。3つに分かれていない、読めないときは `InvalidToken` |
| `verify(token, jwks, issuer, client_id, nonce, now, leeway=60)` | 中身を返す。`alg` が `RS256` でない・`kid` に合う鍵がない・署名が違う・`iss` が違う・`aud`（文字列かリスト）に `client_id` がない・`now >= exp + leeway`・`iat > now + leeway`・`nonce` が違う（`None` も）なら `InvalidToken` |
<!-- /design -->

```bash
python check.py A01-WEB-004-H2
```

チェックの ID トークンは、OpenSSL が作った鍵を使って署名したものです。あなたの `rs256_verify` が OpenSSL の署名を正しいと言えれば、手順が合っています。

できたら、コンテナの中でログインのサービスを動かし、最初から最後まで進めます。

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/06-web/04-oauth
python3 tools/idp.py 9000 &
python3 tools/flow.py 9000 --refresh --revoke
```

## 測ってみよう

`flow.py` を動かすと、次のように進みました（長い値は途中で切っています）。

| 段階 | 結果 |
|---|---|
| ③ 戻り先へ | `302`、`/callback?code=-C16d6Fm…&state=zqlWqVaT…` |
| ⑤⑥ code＋verifier | `200`。アクセストークン（300秒）・リフレッシュトークン・ID トークン |
| ID トークンの中身 | `iss`・`sub: alice`・`aud: shop-app`・`exp`（600秒後）・`nonce` |
| リフレッシュトークンで更新 | `200`。新しいリフレッシュトークン |
| 古いリフレッシュトークンをもう一度 | `400 invalid_grant`（使用済み） |
| 取り消し（`/revoke`）のあとの userinfo | `401` |

### 攻撃を試す

```bash
python3 tools/attack.py 9000 intercept     # csrf・refresh・forge・redirect も
python3 tools/idp.py 9001 --no-pkce --loose-redirect --no-rotation &    # 守りを外したサービス
python3 tools/attack.py 9001 intercept
```

![6つの攻撃について、守りがないときは攻撃が通り、PKCE、state、リフレッシュトークンの入れかえ、署名とaudの確認、戻り先の完全一致で止まったことを示す表の図](img/oauth-attacks.svg)
<p class="fig-caption">1つの守りが、1つの攻撃を止める。全部そろえて初めて安全になる。</p>

- **code の盗み出し：** PKCE なしでは、盗んだ code だけで、攻撃者がトークンを得ました。被害者のアプリは、そのあと同じ code を使えず `invalid_grant` になりました。PKCE ありでは、攻撃者が `invalid_grant` でした
- **ログインのすり替え：** 攻撃者（mallory）は、自分のログインの戻り先の URL を、被害者のアプリで開かせました。state も PKCE も確かめないアプリでは、被害者が mallory としてログインしました。PKCE があると、verifier が合わずに止まりました。state を確かめるアプリは、トークンを取る前にはじきました
- **リフレッシュトークンの盗難：** 入れかえがないと、盗んだトークンは20回中20回使えました。入れかえがあると、使用済みのトークンが使われた時点で、その一族（被害者の新しいトークンも）が取り消されました。被害者はもう一度ログインすることになり、盗まれたことに気づけます
- **にせの ID トークン：** 真ん中を読むだけのアプリは、`alg: none`・HS256・書きかえたトークンで mallory を、ほかのアプリ用のトークンで bob を受け付けました。あなたの `verify` は、全部はじきました
- **戻り先：** 前方一致で比べるサービスは、`http://127.0.0.1:8001.evil.test/steal` のような戻り先にも code を送りました

鍵の生成は、標準ライブラリだけで0.2〜0.6秒でした。ID トークン1つを確かめるのは、約0.1ミリ秒でした。

!!! question "考えてみよう　`A01-WEB-004-Q2`"

    - リフレッシュトークンの使い回しを見つけたとき、ログインのサービスは、被害者のトークンまで取り消しました。被害者は困りますが、それでもこうするのはなぜですか。
    - 練習用のサービスのアクセストークンは、ただのランダムな文字列で、API は userinfo に聞いて確かめます。もしアクセストークンが JWT で、API が署名だけで確かめる作りなら、取り消しはいつ効きますか。期限は、どう決めますか。

!!! info "現場では"

    認可コードフロー＋PKCE を使い、トークンの確かめは、よく使われているライブラリに任せることが多いです。そのとき、受け付ける `alg`、`iss`、`aud` をアプリが指定しているかを、必ず確かめます。RFC 8725 は、ライブラリが受け付けるアルゴリズムをアプリが決められるようにすべきだとしています。
    戻り先は完全一致で登録します。スマホのアプリのリフレッシュトークンは、入れかえるか、端末の鍵に結びつけます（RFC 9700）。

## AIの仕事を確かめよう

```text
スマホのアプリに、Google でログインをつけたいです。サーバーで ID トークンを確かめるコードを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| アルゴリズムを決めているか | 受け付ける `alg` を指定しているか。ヘッダーの `alg` をそのまま信じていないか |
| 中身を全部見ているか | `iss`・`aud`（自分のクライアント ID）・`exp`・`nonce` を確かめているか |
| 鍵の取り方 | 公開鍵を、発行者の `jwks_uri` から取り、`kid` で選んでいるか |
| 実際に | 出てきたコードの判定を、`tokens.json` のにせのトークン（`2-materials/checks/06-web/04-oauth/`）で試す |

## レビューしよう　`A01-WEB-004-R1`

山田さんの設計：`06-web/04-oauth/review/design.md`

- 設計の1つずつについて、どんな攻撃が通るかを、測った結果と、RFC 9700 などの決まりを使って説明してください。
- 「速い」「店の人が何度もログインしなくてよい」という山田さんのねらいを守りながら、直した設計を書いてください。

## Claudeと答え合わせしよう

```text
A01-WEB-004-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ログインは、認可コードフロー＋PKCE。state と nonce を毎回作って確かめる。戻り先は完全一致
    - ID トークンは、署名・`alg`・`iss`・`aud`・`exp`・`nonce` を全部確かめる。真ん中を読むだけでは、誰にでもなりすまされる
    - リフレッシュトークンは入れかえる。使い回しを見つけたら、一族ごと取り消す
    - 1つの守りは1つの攻撃しか止めない。全部そろえる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| challenge が RFC の例と合わない | 普通の base64 ではなく base64url か。末尾の `=` を外しているか |
| 署名がいつも `False` | 署名する部分は、base64url の文字列のまま「ヘッダー.中身」をバイト列にしたもの。読んだ JSON を作り直していないか |
| `m` をバイト列に戻すと長さが合わない | `to_bytes(鍵の長さ, "big")` で、先頭の `00` も含めて鍵の長さにする |
| `aud` がリストのトークンで落ちる | 文字列とリストの両方を受け付けているか |
| `flow.py` で `invalid_grant` | code は1回だけ・60秒だけ使える。同じ code を2回送っていないか |
| サービスが起動しない | 前の `idp.py` が残っている。`kill %1` で止める |

!!! next "次のレベル"

    次のレッスンでは、パスワードそのものをやめるパスキーと、多要素認証のしくみを試します。
