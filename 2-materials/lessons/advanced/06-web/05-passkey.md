---
id: A01-WEB-005
title: パスキーと多要素認証（パスワードの使い回し）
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
  - title: "RFC 4226：HOTP"
    url: "https://www.rfc-editor.org/rfc/rfc4226"
  - title: "RFC 6238：TOTP"
    url: "https://www.rfc-editor.org/rfc/rfc6238"
  - title: "W3C Web Authentication Level 3"
    url: "https://www.w3.org/TR/webauthn-3/"
  - title: "RFC 9053：COSE Initial Algorithms"
    url: "https://www.rfc-editor.org/rfc/rfc9053"
  - title: "NIST SP 800-63B-4：Authentication and Authenticator Management"
    url: "https://pages.nist.gov/800-63-4/sp800-63b.html"
---

# パスキーと多要素認証（パスワードの使い回し）

## このページでできるようになること

- 認証アプリのコード（TOTP）を、RFC の例の値で確かめながら作り、使い回しと総当たりを防げる
- パスキー（WebAuthn）の登録とログインを、サービス側で確かめる処理を作れる
- にせのサイト・写された鍵・総当たりを試し、パスワード・コード・パスキーの強さの違いを説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/05-passkey/lib/p256.py` | 最初からある。楕円曲線 P-256 の ECDSA（練習用。署名と確かめ） |
| `06-web/05-passkey/lib/cbor.py` | 最初からある。CBOR（パスキーの鍵の形）を読み書きする |
| `06-web/05-passkey/tools/authenticator.py` | 最初からある。ブラウザと、パスキーを持つ端末のまね |
| `06-web/05-passkey/tools/scenarios.py` | 最初からある。にせのサイト・総当たり・写された鍵などを試す |
| `06-web/05-passkey/review/` | 最初からある（`A01-WEB-005-R1`で調べる） |
| `06-web/05-passkey/otp.py` | 自分で作る（`A01-WEB-005-H1`） |
| `06-web/05-passkey/webauthn.py` | 自分で作る（`A01-WEB-005-H2`） |

## 案件の場面

!!! case "相談　パスワードの使い回し"

    **北村CTOより：**
    ほかのサイトからもれたパスワードで、会員のアカウントが乗っ取られました。ポイントを使われた会員もいます。ログインを強くしたいです。

    **山田さんより：**
    認証アプリのコードとパスキーを足す計画を書きました。会員から問い合わせが来ないよう、ゆるめにしてあります。

## まずイメージをつかもう

!!! analogy "例えると"

    パスワードは「合言葉」です。合言葉は、にせの店員に聞かれても答えてしまいます。

    - 認証アプリのコードは、30秒ごとに変わる合言葉。でも、にせの店員がすぐに本物の店へ伝えれば、通ってしまう
    - パスキーは、その店の鍵穴にしか合わない鍵。にせの扉の前で差し出しても、合わない
    - 鍵は端末から出ていかない。店が持っているのは、鍵穴の形（公開鍵）だけ

    **例えが合わないところ：** 本物の鍵は形を見れば写せますが、パスキーの秘密鍵は端末の中から出ず、店には公開鍵しか渡りません。店のデータがもれても、ログインには使えません。

![左に、棒で支えた見せかけの扉があり、その陰で人が釣りざおを垂らしている。右では、人が大きな鍵を、本物の扉の鍵穴に合わせようとしている](img/passkey.webp)
<p class="fig-caption">合言葉は聞き出せるが、鍵は本物の鍵穴にしか合わない。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| パスワードの保存 | そのままではなく、遅いハッシュ（bcrypt など）にして保存する |
| 認証の 3 つの要素 | 知っていること（パスワード）・持っているもの（スマホ）・本人の体（指紋） |
| フィッシング | 本物そっくりのにせのサイトで、パスワードを入れさせる |
| 公開鍵の暗号 | 秘密の鍵はサービスに渡さない。サービスは公開鍵だけを持つ |
| 時刻 | Unix 時間は、1970 年 1 月 1 日からの秒数 |

### 認証アプリのコード（TOTP）

| 決まり | 中身 |
|---|---|
| HOTP（RFC 4226） | HMAC-SHA-1(秘密の値, 数え番号8バイト) の最後のバイトの下4ビットを位置にして、そこから4バイト取り、最上位ビットを消して、`10^桁` で割った余り |
| TOTP（RFC 6238） | 数え番号を `(今の時刻 − T0) ÷ 30秒`（切り捨て）にした HOTP。T0 は0 |
| ずれの許し方 | RFC 6238 は、ネットワークの遅れのために、多くても1つ前の区切りまでを勧めている |
| 使い回し | 一度受け付けたコードを、もう一度受け付けてはいけない（RFC 6238、NIST SP 800-63B） |
| 回数の制限 | NIST SP 800-63B は、続けてまちがえる回数を、多くても100回までに制限する |

NIST SP 800-63B は、パスワードも OTP（ワンタイムパスワード）も、フィッシングに強くない（phishing-resistant ではない）としています。人が見て打ちこむものは、どのサイトに打ちこんだかと結びついていないからです。

### パスキー（WebAuthn）

![authenticatorDataのrpIdHash、flags、signCountと、clientDataJSONのtype、challenge、originに、まとめて署名がかかることを示す図](img/passkey-data.svg)
<p class="fig-caption">署名には「どのサイトか」（rpIdHash と origin）が入っている。</p>

- 登録：端末がサイト（rp_id）ごとに鍵の組を作り、公開鍵をサイトに渡す
- ログイン：サイトの challenge に、端末が秘密鍵で署名する
- ブラウザは、clientDataJSON の origin に、今開いているページの origin を入れます。ページは、自分と関係ない rp_id を使えません

ログインのとき、サイトは次を確かめます（WebAuthn の「Verifying an Authentication Assertion」）。

| 確かめること | 中身 |
|---|---|
| `type` | ログインなら `webauthn.get`（登録なら `webauthn.create`） |
| `challenge` | 自分が出した challenge の base64url と同じか |
| `origin` | 自分のサイトの origin か |
| `rpIdHash` | 自分の rp_id の SHA-256 か |
| flags | UP（その場にいる）が立っているか。本人の確認を求めるなら UV も |
| 署名 | 登録した公開鍵で、`authenticatorData ‖ SHA-256(clientDataJSON)` への署名が正しいか |
| `signCount` | どちらかが0でなく、新しい値が前の値以下なら、写された鍵かもしれないという「しるし」（どうするかはサイトが決める） |

公開鍵は COSE という形（CBOR）で入っています。ES256 の鍵は、`1: 2`（EC2）・`3: -7`（ES256）・`-1: 1`（P-256）・`-2: x`・`-3: y` です。

!!! question "考えてみよう　`A01-WEB-005-Q1`"

    - パスワードに認証アプリのコードを足すと、もれたパスワードでのまとめての乗っ取りは防げます。では、にせのサイトに誘われた場合も防げますか。
    - パスキーの署名に origin と rpIdHash が入っていることは、にせのサイトに対して、どう効きますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>多要素認証 | 知っているもの・持っているもの・本人の体など、種類の違う確かめを組み合わせること |
| <span class="term-star">★</span>TOTP | 時刻から作る、30秒ごとに変わるワンタイムパスワード |
| <span class="term-star">★</span>パスキー・WebAuthn | サイトごとの鍵の組でログインするしくみ / そのためのブラウザの決まり |
| <span class="term-star">★</span>フィッシング | にせのサイトに誘い、パスワードやコードを入れさせる攻撃 |
| <span class="term-star">★</span>パスワードリスト攻撃 | ほかのサイトからもれたパスワードで、まとめてログインを試す攻撃 |
| ☆signCount | 署名のたびに増える数。写された鍵に気づく手がかり |

## 自分で作ろう　`A01-WEB-005-H1`

**作るファイル：** `06-web/05-passkey/otp.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 06-web/05-passkey/otp.py
```

<!-- design:06-web/05-passkey/otp.py -->
| 作るもの | すること |
|---|---|
| `from_base32(s)` | 認証アプリに登録する形（base32）をバイト列に。空白・小文字・`=` の省略を許す |
| `hotp(key, counter, digits=6, algo="sha1")` | 上の決まりで、`digits` 桁の文字列（前を0で埋める）。`algo` は `sha1`・`sha256`・`sha512` |
| `totp(key, t, step=30, digits=6, algo="sha1", t0=0)` | 数え番号を `(t − t0) // step` にした `hotp` |
| `verify(key, code, t, used, window=1, step=30, digits=6, algo="sha1")` | 今の区切りと、前後 `window` 個の区切りで合うかを見る。合えば区切りの番号を返し、`used`（集合）に入れる。数字で `digits` 桁でない・合わない・`used` にある区切りなら `None`。比べるのは `hmac.compare_digest` で |
| `Lockout(max_failures=10)` | `attempt(ok)`：止まっていれば `False`。そうでなければ、成功なら数を0に、失敗なら1足して `ok` を返す。`locked`：数が `max_failures` 以上なら `True` |
<!-- /design -->

```bash
python check.py A01-WEB-005-H1
```

チェックは、RFC 4226 の付録 D と RFC 6238 の付録 B の、例の値を使います。

## 自分で作ろう　`A01-WEB-005-H2`

**作るファイル：** `06-web/05-passkey/webauthn.py`（`from lib import cbor, p256` で、最初からある部品を使う）

<!-- design:06-web/05-passkey/webauthn.py -->
| 作るもの | すること |
|---|---|
| `WebAuthnError`・`CloneSuspected` | `ValueError` を継いだ例外 / それを継いだ、写された鍵の疑いの例外 |
| `parse_client_data(raw)` | JSON を辞書に。読めない・辞書でなければ `WebAuthnError` |
| `cose_to_key(k)` | COSE の辞書を `(x, y)` の整数に。EC2・ES256・P-256 でない、または `x`・`y` が32バイトでなければ `WebAuthnError` |
| `parse_auth_data(ad)` | 辞書：`rp_id_hash`（32バイト）・`flags`（`UP` 0・`UV` 2・`BE` 3・`BS` 4・`AT` 6・`ED` 7 ビット目の真偽）・`sign_count`（4バイト、ビッグエンディアン）・`cred_id`・`public_key`（AT のときだけ。37バイト目からの16バイトをとばし、2バイトの長さ・鍵の番号・COSE の鍵。ないときは `None`）。37バイト未満は `WebAuthnError` |
| `RelyingParty(rp_id, origin, require_uv=False)` | `pending`（出した challenge の集合）と `creds`（鍵の番号 → `{"user", "pub", "sign_count"}`）を持つ |
| `challenge()` | 32バイトのランダムな値を作り、`pending` に入れて返す |
| `register(user, client_data_json, auth_data)` | 上の表の `type`（`webauthn.create`）・`challenge`（`pending` にあれば消す）・`origin`・`rpIdHash`・UP・（求めるなら）UV を確かめる。BE がないのに BS があれば、はじく。AT がない・登録済みの鍵ならはじく。鍵を `creds` に入れて、鍵の番号を返す |
| `login(cred_id, client_data_json, auth_data, signature)` | 登録済みの鍵か、同じ確かめ（`type` は `webauthn.get`）、`p256.verify` で署名、`signCount` を確かめ、利用者の名前を返す。`signCount` のしるしが出たら `CloneSuspected`。それ以外の失敗は `WebAuthnError` |
<!-- /design -->

```bash
python check.py A01-WEB-005-H2
```

チェックの署名は、OpenSSL の P-256 の鍵で作ったものです。

## 測ってみよう

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/06-web/05-passkey
python3 tools/scenarios.py all
```

### にせのサイト

![にせのサイトに誘われたとき、パスワードと認証アプリのコードは本物のサイトへ渡されてログインされ、パスキーはブラウザが断るかoriginの違いではじかれることを示す図](img/passkey-phish.svg)
<p class="fig-caption">打ちこむものは渡ってしまう。パスキーは、どのサイトかが署名に入る。</p>

| 試したこと | 結果 |
|---|---|
| にせのサイトに打ったコードを、4秒後に攻撃者が本物のサイトへ | ログインできた |
| そのあと、同じコードをもう一度 | はじかれた（使い回しの防止） |
| にせのページが、本物の rp_id（`shop.example`）でパスキーを頼む | ブラウザが断った |
| にせのページが、自分の rp_id でパスキーを頼む | 端末に、そのサイトの鍵がない |
| にせのサイト用の署名を、本物のサイトへ渡す | `origin が違う` ではじかれた |

### 総当たりと、もれたパスワード

![6桁のコードは、前後1区切りなら真ん中61分、前後10区切りなら真ん中5分で当たった。100回で止めると5回とも止まった。もれたパスワードで1000人中280人が乗っ取られ、認証アプリを足すと0人](img/passkey-attacks.svg)
<p class="fig-caption">受け付ける区切りを広げるほど、当たりやすくなる。回数の制限が決め手。</p>

- 1秒に100回、6桁のコードをでたらめに試しました（時計はまね）。回数を制限しないと、前後1区切りでも、30回の真ん中で61分（最短75秒）で当たりました
- 受け付ける区切りを前後10にすると、当たりの数が3つから21になり、真ん中で5分（最短25秒）でした
- 100回まちがえたら止めると、5回とも止まりました。止まるまでに当たる見込みは、約100×3÷100万＝0.03%です
- 1000人のうち30%がパスワードを使い回しているとして、もれた一覧で試すと280人が乗っ取られました。コードを知らない攻撃者には、認証アプリを足すと0人でした

### 写された鍵

alice の端末で3回ログインしたあと、同じ鍵を写した端末でログインしました。`signCount` が3のまま増えなかったので、`CloneSuspected` ではじきました。

標準ライブラリだけの練習用の P-256 では、鍵を作って署名し、20回確かめるのに、1回あたり約8ミリ秒かかりました。

!!! question "考えてみよう　`A01-WEB-005-Q2`"

    - 「パスキーをなくしたら、メールのリンクだけでログインできる」作りにすると、全体の強さはどうなりますか。
    - `signCount` がずっと0の端末もあります。その場合、写された鍵には、どう気づけばよいでしょうか。

!!! info "現場では"

    パスキーを勧めつつ、使えない人のために認証アプリなどを残すことが多いです。そのとき、いちばん弱い入り口（取り戻しの手続き・SMS・メールのリンク）で、全体の強さが決まります。取り戻しのときは、本人の確認を強くし、ほかの端末に知らせます。
    パスキーを確かめる処理は、よく使われているライブラリに任せます。このレッスンで作ったのは、ライブラリの中で何が確かめられているかを知るためです。

## AIの仕事を確かめよう

```text
会員サイトに、パスキーでのログインを足したいです。サーバーで確かめる処理を書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| origin と rpIdHash を確かめているか | 「ブラウザが正しく作るから」と省いていないか |
| challenge を使い捨てにしているか | サーバーが出した値か、使ったら消しているか |
| 署名の中身 | `authenticatorData ‖ SHA-256(clientDataJSON)` に対して確かめているか |
| 実際に | 出てきた処理に、`passkey.json` のにせのデータ（`2-materials/checks/06-web/05-passkey/`）を渡して、はじくかを見る |

## レビューしよう　`A01-WEB-005-R1`

山田さんの計画：`06-web/05-passkey/review/plan.md`

- 計画の1つずつについて、どんな攻撃が通るかを、測った結果と決まり（RFC・NIST SP 800-63B・WebAuthn）を使って説明してください。
- 「会員から問い合わせが来ないように」というねらいも考えながら、直した計画を書いてください。

## Claudeと答え合わせしよう

```text
A01-WEB-005-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - パスワードの使い回しには、多要素認証が効く。でも、打ちこむコードはフィッシングで渡ってしまう
    - パスキーは、署名に origin と rpIdHash が入るので、にせのサイトでは使えない。サイトは公開鍵しか持たない
    - コードは、受け付ける区切りを狭く、一度だけ、まちがえる回数を制限する
    - 取り戻しの手続きなど、いちばん弱い入り口が全体の強さを決める

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| HOTP が RFC の値と合わない | 数え番号を8バイトのビッグエンディアンにしているか。最上位ビットを消しているか（`& 0x7FFFFFFF`） |
| 8桁の値の先頭の0が消える | `zfill(digits)` で前を0で埋めているか |
| 公開鍵が読めない | 鍵の番号の長さ（2バイト）のあとに鍵の番号があり、その次から CBOR が始まる |
| 署名がいつも正しくない | 署名するのは `authenticatorData` と、clientDataJSON の SHA-256 をつないだもの。clientDataJSON そのものではない |
| 2回目のログインで challenge がないと言われる | challenge は1回ごとに `challenge()` で作り直す |

!!! next "次のレベル"

    次のレッスンでは、注文の状況をすぐ店に知らせるリアルタイム通信を、WebSocket と SSE で作って比べます。
