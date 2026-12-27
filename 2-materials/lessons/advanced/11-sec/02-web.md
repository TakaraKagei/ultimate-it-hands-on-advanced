---
id: A01-SEC-002
title: Webの脆弱性を攻めて直す
level: 上級
area: セキュリティ
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
  browser: "Chrome 156 系で測定"
sources:
  - title: "OWASP Cheat Sheet Series：SQL Injection Prevention"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html"
  - title: "OWASP Cheat Sheet Series：Server Side Request Forgery Prevention"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html"
  - title: "OWASP Cheat Sheet Series：Cross-Site Request Forgery Prevention"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html"
  - title: "OWASP Cheat Sheet Series：DOM based XSS Prevention"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html"
  - title: "MDN：Set-Cookie（SameSite）"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie"
  - title: "MDN：Site（サイトの決め方）"
    url: "https://developer.mozilla.org/en-US/docs/Glossary/Site"
  - title: "MDN：Content-Security-Policy（インラインのスクリプトとイベントハンドラ）"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy"
  - title: "MDN：CSP script-src"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src"
---

# Webの脆弱性を攻めて直す

## このページでできるようになること

- SQL インジェクション・SSRF・CSRF・DOM の XSS を、手元の練習用のポータルで再現し、どこで「データ」が「命令」に変わるかを説明できる
- 安全な SQL の組み立てと、取りに行ってよい URL の判定を、IP の別の書き方まで含めて作れる
- SameSite の決まりをプログラムにして、本物のブラウザで測った結果と合うかを確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/02-web/app/portal.py` | 最初からある。店舗ポータル（わざと4つの穴を残してある） |
| `11-sec/02-web/app/portal_fixed.py` | 最初からある。黒田さんの診断を受けて直した版 |
| `11-sec/02-web/tools/web_lab.py` | 最初からある。ポータル・攻撃者のページ・社内だけのサービスを手元で動かす |
| `11-sec/02-web/fixtures/` | 最初からある。サーバー側の攻撃の結果（`server_probes.json`）と、ブラウザで測った結果（`browser.json`） |
| `11-sec/02-web/review/yamada_web_fix.md` | 最初からある。山田さんの直し方（`A01-SEC-002-R1`で調べる） |
| `11-sec/02-web/safe.py` | 自分で作る（`A01-SEC-002-H1`） |
| `11-sec/02-web/csrf.py` | 自分で作る（`A01-SEC-002-H2`） |

## 案件の場面

!!! case "相談　店舗ポータルの診断で、4つ見つかりました"

    **黒田さん（セキュリティ）より：**
    店長さん向けのポータルを診断しました。検索・写真の取り込み・メールアドレスの変更・お知らせのページに、それぞれ穴があります。どれも「外から来たものを、そのまま信じた」のが原因です。

    **山田さんより：**
    今日中に直します。Cookie に SameSite を付けたし、HttpOnly にもしたので、半分はもう大丈夫だと思います。

    **北村CTOより：**
    直したら、同じ攻撃をもう一度試してください。ブラウザの話は、本物のブラウザで確かめること。

## まずイメージをつかもう

!!! analogy "例えると"

    カフェの4つの「うっかり」です。

    - 注文票の欄に「それと金庫も開けて」と書かれ、料理人が票の続きとして読んでしまう（SQL インジェクション）
    - 「この写真を取ってきて」と頼まれた店員が、客の入れない裏の棚まで取りに行ってしまう（SSRF）
    - 会員証を持った客が、知らない人のチラシにつられて、店のカウンターで変更届に署名してしまう（CSRF）
    - 客が貼った付箋を、店員が店からの指示として読んでしまう（XSS）

    **例えが合わないところ：** 人は「おかしい」と気づけますが、プログラムは気づきません。決まったとおりに読むので、「どこまでがデータか」を、作る側が仕組みで分ける必要があります。

![4つの場面。長い注文票を受けた料理人が金庫を開ける。頼まれた店員が裏の棚へ行く。会員証の客が書類に署名する。黒板に貼られた客の付箋を店員が読む](img/web.webp)
<p class="fig-caption">どれも、外から来たものを「命令」として扱ってしまった。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| Cookie | サーバーが `Set-Cookie` で渡し、ブラウザが次から自動で送り返す小さな値。ログインの印に使う |
| オリジン | scheme・ホスト・ポートの組。3つとも同じなら同じオリジン |
| プレースホルダー | SQL の文の値の場所に `?` を置き、値は別に渡すしくみ。値は文として読まれない |
| DOM | ブラウザの中のページの木。JavaScript で書きかえられる |
| ループバック | 自分自身を指すアドレス（`127.0.0.1`・`::1`）。外からは届かない |

### 4つの攻撃

![4つの攻撃が、外から来た文字をどこで信じるか。SQLにつなぐ、内側へ取りに行く、Cookieを付けて送る、innerHTMLで入れる。右は直し方](img/web-attacks.svg)
<p class="fig-caption">どれも、外から来た文字を、命令や行き先として使ったのが原因。</p>

| 攻撃 | 何が起きるか | OWASP の主な対策 |
|---|---|---|
| SQL インジェクション | 入力が SQL の文の一部として読まれる | 値はプレースホルダーで渡す。列名や並び順は、決めた選択肢の中から選ぶ。手での置きかえ（エスケープ）は強く勧めない |
| SSRF | サーバーが、攻撃者の指した先（社内・クラウドのメタデータ）へ取りに行く | 行き先を許可の一覧で決める。転送はたどらない。IP は別の書き方（16進・8進など）も考えて、読み取った結果で比べる |
| CSRF | 別のページが、ログイン中のブラウザに要求を送らせる | ログインと結びついたトークン、`Sec-Fetch-Site` や `Origin` の確認。状態を変える操作に GET を使わない |
| DOM の XSS | URL などの文字が、ページの中でスクリプトとして動く | `innerHTML` ではなく `textContent` で入れる。CSP を重ねる |

### SameSite と「サイト」

MDN の説明では、**サイト**は「公開の接尾辞（Public Suffix List の項目）とその左の1つ」で決まり、ポートは見ません。scheme も見る決め方は「schemeful same-site」と呼ばれます。`localhost:8601` と `localhost:8602` は同じサイト、`localhost` と `127.0.0.1` は別のサイトです。

Cookie の `SameSite` は、別のサイトから来た要求に Cookie を付けるかを決めます。

| SameSite | 同じサイトから | 別のサイトから |
|---|---|---|
| `Strict` | 付ける | 付けない |
| `Lax` | 付ける | ページごとの移動で、安全なメソッド（GET など）のときだけ付ける。POST や画像には付けない |
| `None` | 付ける | 付ける（`Secure` も必要） |

`SameSite` を書かないとき、`Lax` として扱うブラウザがあります。その場合は、Cookie を作ってから2分以内なら、別のサイトからの POST にも付ける例外があると、MDN は書いています。このレッスンのポータルは `SameSite=Lax` をはっきり書いています。

!!! question "考えてみよう　`A01-SEC-002-Q1`"

    - 店のブログ `blog.komorebi.co.jp` が乗っ取られました。ポータルは `portal.komorebi.co.jp` で、Cookie は `SameSite=Lax` です。ブログに置かれたフォームから、ポータルのメールの変更（POST）は通りますか。測定の「同じサイト・別のポート」の結果を手がかりに考えてください。
    - `SameSite=Strict` にすると、店長がメールのリンクからポータルを開いたとき、何が起きますか。それでも Strict にする価値はありますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>SQLインジェクション | 入力が SQL の文の一部として読まれ、思わない操作をされること |
| <span class="term-star">★</span>SSRF | サーバーに、攻撃者の指した先へ要求を出させること。社内やクラウドのメタデータが狙われる |
| <span class="term-star">★</span>CSRF | 別のページが、ログイン中の利用者のブラウザに、望まない要求を送らせること |
| <span class="term-star">★</span>XSS | 攻撃者の文字が、ページの中でスクリプトとして動くこと。DOM の XSS は、ブラウザの中の JavaScript が原因のもの |
| ☆SameSite | 別のサイトからの要求に Cookie を付けるかを決める属性。Strict・Lax・None |
| ☆CSP | ページで動かしてよいスクリプトなどを、ヘッダーでブラウザに伝えるしくみ |
| ☆nonce | 1回だけ使う値。CSP では、その値を付けた `script` だけを動かす |

## 自分で作ろう　`A01-SEC-002-H1`

**作るファイル：** `11-sec/02-web/safe.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:11-sec/02-web/safe.py -->
| 作るもの | すること |
|---|---|
| `search_sql(word, sort="name")` | `(sql, params)`。`menu` から名前に word を含む `name, price` を探す。値は `?` で渡し、LIKE の `\`・`%`・`_` は `\` を前に付けてただの文字にする（`ESCAPE '\'`）。sort は `name` か `price` だけ（ほかは `ValueError`） |
| `host_of(url)` | `(scheme, ホスト, userinfo があるか)`。ホストは小文字、IPv6 の `[]` は外す。ホストがなければ `ValueError` |
| `ip_of(host)` | IP として読めれば `ipaddress` のオブジェクト、読めなければ `None`。IPv4 は `127.1`・`2130706433`・`0x7f.1`・`0177.0.0.1` のような昔からの書き方も読む（`socket.inet_aton` が使える） |
| `is_public(ip)` | インターネットのアドレスなら True。`::ffff:127.0.0.1` のような IPv4 を写した IPv6 は、中の IPv4 で判定する |
| `is_safe_url(url, allowed_hosts=None, resolve=None)` | `(よいか, 理由)`。順に、scheme が http・https 以外 → `scheme`、ホストなし → `host`、userinfo → `userinfo`。allowed_hosts があれば、その中だけ（ほかは `not_allowed`）。なければ、IP か `resolve(host)` の IP がすべて公開のアドレスなら `ok`、1つでも違えば `private`。名前で resolve がなければ `no_resolver` |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-SEC-002-H1
```

## 自分で作ろう　`A01-SEC-002-H2`

**作るファイル：** `11-sec/02-web/csrf.py`

<!-- design:11-sec/02-web/csrf.py -->
| 作るもの | すること |
|---|---|
| `site_of(url, suffixes=SUFFIXES)` | `(scheme, サイト)`。サイトは接尾辞（`SUFFIXES = {"com", "net", "jp", "co.jp", "example", "github.io"}`）とその左の1つ。IP と、接尾辞に当たらない名前（`localhost`）はホストそのもの。ポートは見ない |
| `same_site(a, b)` | scheme とサイトが同じなら True |
| `cookie_sent(samesite, kind, from_url, to_url)` | kind は `navigate_get`・`form_post`・`subresource`。上の表の決まりで、Cookie が付くかを返す |
| `make_token(key, sid)` | ログイン（sid）と結びついたトークン。HMAC-SHA256 の16進 |
| `check_token(key, sid, token)` | `hmac.compare_digest` で比べる。sid か token が空なら False |
| `origin_ok(headers, allowed)` | Origin が allowed にあれば True。Origin がない（か `null`）ときは `Sec-Fetch-Site` が `same-origin` なら True。キーの大文字小文字は区別しない |
| `predict(rows, samesite="Lax")` | `browser.json` の行のうち kind と `original.cookie_sent` があるものについて、`[(attack, from, 予想, 測った値)]` |
<!-- /design -->

```bash
python check.py A01-SEC-002-H2
```

## 測ってみよう

### サーバー側の攻撃（SQL インジェクション・SSRF）

```bash
python 11-sec/02-web/tools/web_lab.py probe
```

ポータルの2つの版を、自分のパソコンの中（`127.0.0.1` の 8601）で順に動かして試します。社内だけのサービスのつもりの 8604 は、練習用の偽の鍵を返すだけです。外には何も送りません。

| 試したこと | 穴のある版 | 直した版 |
|---|---|---|
| 検索に `x' UNION SELECT email, password_hash FROM users--` | 利用者 2 人のメールとパスワードのハッシュが出た | 0 件（そういう名前の商品を探しただけ） |
| 検索に `'` だけ | 500 と一緒に、SQL の文と失敗の中身が返った | 中身のない結果 |
| 写真の URL に `http://127.0.0.1:8604/…` | 偽の鍵が返った | 400 |
| `localhost`・`2130706433`・`127.1` で同じ所を指す | どれも偽の鍵が返った | どれも 400 |
| 攻撃者のページの転送（302）で 8604 へ | 転送をたどって、偽の鍵が返った | 400（そもそも決めたホストではない） |
| `file:///etc/services` | 手元のファイルが 600 文字読めた | 400 |

![127.0.0.1、localhost、10進の2130706433、省略の127.1、転送、file:のどれでも、穴のある版は内側の偽の鍵やファイルを返した。直した版は全部400で拒否した](img/web-ssrf.svg)
<p class="fig-caption">禁止の一覧は、書き方を変えるだけで通り抜けられる。</p>

!!! tip "名前を使う攻撃は、ここでは試さない"

    `https://店の写真のホスト@127.0.0.1/` のような userinfo を使う URL や、名前の問い合わせ（DNS）の答えをすり替える攻撃は、名前の問い合わせが外へ出るので、`probe` では試しません。H1 の `is_safe_url` のテストで扱います。

### ブラウザの攻撃（CSRF・DOM の XSS）

```bash
python 11-sec/02-web/tools/web_lab.py serve original   # 直した版は fixed。Ctrl-C で止める
```

表示された URL を、自分のブラウザで順に開きます。まず `http://localhost:8601/login?user=alice` でログインし、次に攻撃者のページを開きます。何が起きたかは `11-sec/02-web/out/events.jsonl` に記録されます。下の表は、Chrome 156 系で測った結果（`fixtures/browser.json`）です。

![別のサイトからは、GETの移動だけCookieが付いて変えられた。同じサイトの別のポートからは、POSTも画像も変えられた。直した版は全部拒否した](img/web-samesite.svg)
<p class="fig-caption">SameSite=Lax は「別のサイト」しか止めない。同じサイトの中の別のページは、止めない。</p>

- 別のサイト（`127.0.0.1:8603`）からの `location = …` の移動（GET）では、Cookie が付き、メールが変えられた。Lax でも GET の移動には付けるので、GET で状態を変えたのが穴
- 別のサイトからの POST と画像では、Cookie が付かず、穴のある版でも 401 だった
- 同じサイト・別のポート（`localhost:8602`）からは、POST も画像も Cookie が付き、変えられた
- 直した版は、GET を 405、別のサイトの POST を「Cookie が来なかった」、同じサイトの POST を「Origin が違う」で断った。自分の設定のページのフォーム（トークン付き）からは変えられた
- `/note#<img src=x onerror=…>` を開くと、穴のある版ではスクリプトが動き、alice のログインのまま `/__report` に送った。Cookie は HttpOnly でも、ページの中からの要求には自動で付く
- 直した版の `/note` は、`textContent` なので文字のまま表示された
- 直した版の `/note-legacy`（innerHTML のまま）では、img は入ったが、CSP が onerror を止めた。ブラウザのコンソールに、インラインのイベントハンドラが CSP に反するという誤りが出た

![#の後ろのimgの文がinnerHTMLで入り、onerrorが動いて利用者として送った。textContentでは文字として表示され、CSPのnonceではimgは入ったが動かなかった](img/web-xss.svg)
<p class="fig-caption">入れ方を直すのが本体。CSP は、直し忘れに備える2つ目の守り。</p>

自分の `csrf.py` の `predict` で、5つの測定のすべてで、予想と測った値が合いました。

!!! question "考えてみよう　`A01-SEC-002-Q2`"

    - 山田さんは「HttpOnly にしたので、XSS が起きても大丈夫」と言いました。測った結果を使って、何が守られ、何が守られないかを説明してください。
    - `is_safe_url` で「名前を引いた IP が公開のアドレスなら ok」と判定したあと、`urlopen(url)` に URL をそのまま渡すと、どんな攻撃が残りますか。どう直しますか。

!!! info "現場では"

    SQL は、ORM やクエリビルダーの値の渡し方を使い、文字をつなぐ書き方は、レビューと静的解析で見つけます。SSRF は、取りに行く仕事を別のサービスに分け、ネットワークの出口でも社内やメタデータへの通信を止めます。クラウドでは、メタデータの取得にトークンを求める設定（AWS の IMDSv2 など）も使います。
    CSRF は、フレームワークの仕組み（トークンや `Sec-Fetch-Site` の確認）を使い、自分で作りません。XSS は、テンプレートの自動のエスケープと `textContent` を基本にし、CSP は、最初は報告だけのモード（`Content-Security-Policy-Report-Only`）で、壊れる所を探してから強めます。

## AIの仕事を確かめよう

```text
URL を受け取って、その先の画像を取ってくる API を Python で作ってください。
SSRF に気をつけてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 禁止の一覧で済ませていないか | `127.0.0.1` や `localhost` の文字を探すだけになっていないか。`2130706433`・`127.1`・`[::ffff:127.0.0.1]` を、自分の `is_safe_url` と AI のコードの両方に通して比べる |
| 転送をたどらないか | AI のコードに、攻撃者のページの `/redirect` を渡して確かめる |
| 確かめた IP につなぐか | 名前を引いて確かめたあと、もう一度名前を引いてつないでいないか（確かめた IP と、つなぐ IP が違いうる） |
| 外に問い合わせない試し方か | テストで本物の名前を引かず、`resolve` を差しかえられるか |
| CSRF・XSS の説明が測定と合うか | 「SameSite で CSRF は防げる」「HttpOnly で XSS は大丈夫」と書いていないか。`browser.json` の結果と比べる |

## レビューしよう　`A01-SEC-002-R1`

山田さんの直し方：`11-sec/02-web/review/yamada_web_fix.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `safe.py`・`csrf.py` と測った結果を使って説明してください。
- 正しい直し方の一覧を書いてください。

## Claudeと答え合わせしよう

```text
A01-SEC-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 4つの攻撃はどれも、外から来た文字を、命令や行き先として扱ったのが原因
    - SQL は値をプレースホルダーで渡し、列名や並び順は決めた選択肢から選ぶ
    - SSRF は許可の一覧で行き先を決め、転送をたどらず、確かめた IP につなぐ。禁止の一覧は書き方を変えて抜けられる
    - SameSite は「別のサイト」しか止めず、Lax は GET の移動を止めない。トークンと Origin（`Sec-Fetch-Site`）の確認が本体で、GET で状態を変えない
    - XSS は `textContent` で入れるのが本体。HttpOnly は Cookie を読ませないだけで、利用者としての要求は止めない。CSP は2つ目の守り

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ip_of("127.1")` が `None` になる | `ipaddress` は昔からの書き方を読まない。`socket.inet_aton` で読んでから `IPv4Address` にする |
| `file:///etc/passwd` の理由が `host` になる | scheme を、ホストより先に確かめているか |
| `same_site("https://a.github.io", "https://b.github.io")` が True になる | 接尾辞の一覧で、長い方（`github.io`）にも当たるように探しているか |
| ブラウザで試しても、メールが変わらない | 先に `http://localhost:8601/login?user=alice` を開いたか。`127.0.0.1:8601` で開くと別のサイトになり、Cookie の扱いが変わる |
| `serve` で `Address already in use` | 前に動かしたものが残っている。`Ctrl-C` で止めたか確かめる |

!!! next "次のレベル"

    次の `A01-SEC-003` では、暗号を正しく使います。見つかった自作の暗号を、認証付きの暗号（AEAD）・パスワードのハッシュ・鍵の管理に置きかえます。
