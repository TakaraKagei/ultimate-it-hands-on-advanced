---
id: A01-CAP-005
title: 守る（他人のポイントが見える）
level: 上級
area: 総合プロジェクト
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  sqlite: "3.54"
sources:
  - title: "OWASP API Security Top 10 2023：API1 Broken Object Level Authorization"
    url: "https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/"
  - title: "OWASP API Security Top 10 2023：API3 Broken Object Property Level Authorization"
    url: "https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/"
  - title: "OWASP Cheat Sheet Series：SQL Injection Prevention"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html"
  - title: "OWASP：Path Traversal"
    url: "https://owasp.org/www-community/attacks/Path_Traversal"
  - title: "Microsoft Learn：Threat Modeling Tool threats（STRIDE）"
    url: "https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats"
  - title: "CWE-209：Generation of Error Message Containing Sensitive Information"
    url: "https://cwe.mitre.org/data/definitions/209.html"
---

# 守る（他人のポイントが見える）

## このページでできるようになること

- 自分たちの API のデータの流れに、STRIDE の 6 つの脅威を当てはめられる
- 他人の情報・項目の書きかえ・SQL インジェクション・パストラバーサル・エラーの全文を、127.0.0.1 で自分で攻めて確かめられる
- 攻めをテストにして、直したあとも毎回動かせる
- 持ち主・受け付ける項目・値の範囲・ファイルの場所を、サーバーで確かめて直せる

!!! warning "攻めるのは、自分の手元だけ"

    このレッスンの攻め方は、自分の PC の 127.0.0.1 で動かす練習用の API にだけ使います。許可のないサービスに試すことは、法律で禁じられています。

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `17-cap/day/tools/ai_members_api.py` | 最初からある。AI が最初に書いた会員とポイントの API（わざと危ない例） |
| `17-cap/day/tools/attack_env.py` | 最初からある。攻める練習の場（2 人分の注文・レシート・隣に置いた練習用の設定ファイル）を一時フォルダに作る |
| `17-cap/day/tools/run_attacks.py` | 最初からある。自分の攻め方で、AI の案と自分の案を攻めてみる |
| `17-cap/day/review/yamada_security.md` | 最初からある。山田さんの案（`A01-CAP-005-R1`で調べる） |
| `17-cap/day/security/attacks.py` | 自分で作る（`A01-CAP-005-H1`） |
| `17-cap/day/app/members_api.py` | 自分で作る（`A01-CAP-005-H2`） |

## 案件の場面

!!! case "相談　会員とポイントの API"

    **鈴木さんより：**
    アプリにポイントと会員情報の画面を足します。AI に API を作ってもらいました（`tools/ai_members_api.py`）。

    **山田さんより：**
    動きは確かめました。気をつけることもまとめています（`review/yamada_security.md`）。

    **黒田さんより：**
    公開の前に、攻める側の目で確かめてください。直したあとも、同じ攻めを毎回自動で試せるようにしてください。

## まずイメージをつかもう

!!! analogy "例えると"

    店の奥には、会員ごとのロッカーと、ポイントの帳面があります。

    - 入口で会員証を見るだけでは足りない。ロッカーを開けるたびに「この人の箱か」を確かめる（持ち主の確かめ）
    - 「名前を変えたい」と書いた紙に「ポイント 99999」と書き足されても、名前の欄しか読まない（受け付ける項目を決める）
    - 「この棚の、この箱を」と言われても、棚の外の倉庫には案内しない（パストラバーサルを防ぐ）
    - ポイントを使うたびに帳面に書く。あとで「使っていない」と言われても確かめられる（監査の記録）

    **例えが合わないところ：** 店なら怪しい人は見て分かりますが、API では正しいトークンを持った利用者が、少し変えた頼みを送ってきます。見た目では区別できないので、1 つずつ規則で確かめます。

![入口で店員が会員証と顔を見比べ、棚では他人の箱を自分の鍵で開けようとする人がいる。机では記録を書き、窓の前で守る人が立つ](img/guard.webp)
<p class="fig-caption">入口だけでなく、箱ごとに確かめる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 脅威モデリング | データの流れを描き、どこで何が起きうるかを洗い出す（11 章 脅威モデリング） |
| Web の脆弱性 | SQL インジェクションなどを攻めて直す（11 章 Webの脆弱性を攻めて直す） |
| 認可 | 誰が何をしてよいかを、サーバーで決める（11 章 認可の設計） |
| 404 で隠す | 他人の注文は、あるかどうかも伝えない（17-01 の約束） |
| 条件付きの UPDATE | 足りなければ 0 行にして、引きすぎない（17-02） |

### 公式の説明・資料より

| こと | 説明 |
|---|---|
| STRIDE | Spoofing（なりすまし）・Tampering（改ざん）・Repudiation（否認）・Information disclosure（漏えい）・Denial of service（使えなくする）・Elevation of privilege（権限の昇格）（Microsoft） |
| 否認 | 操作をたどれないと、利用者が「していない」と言っても、ほかの人が確かめられない（Microsoft） |
| 持ち主の確かめ（API1） | クライアントから来た値で記録を読むすべての機能で、ログインした人がその記録を扱えるかを確かめる。確かめをテストにし、テストが落ちる変更は出さない（OWASP） |
| 項目の確かめ（API3） | 利用者の入力を、自動でオブジェクトの項目に入れない（Mass Assignment）。利用者が変えてよい項目だけを変えられるようにする（OWASP） |
| SQL | 値はパラメーター付きのクエリで渡す。表や列の名前は、アプリが決めた選択肢から選ぶ（OWASP） |
| パストラバーサル | ファイルを指す値に「../」などを入れ、置き場所の外のファイルを読む攻撃（OWASP） |
| エラーの中身 | 環境・利用者・データの、知られては困る情報を含むエラーを返す弱点（CWE-209） |

!!! question "考えてみよう　`A01-CAP-005-Q1`"

    - `tools/ai_members_api.py` を読み、STRIDE の 6 つのそれぞれについて、この API で起きうることを 1 つずつ挙げてください。
    - 山田さんは「会員の名前は推測しにくいので、持ち主は確かめない」と書きました。この考えのどこが危ないでしょう。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>BOLA（オブジェクト単位の認可の不備） | ID を変えるだけで、他人の記録を読んだり変えたりできる弱点 |
| <span class="term-star">★</span>Mass Assignment | 送られた項目を、そのまま記録の項目に書きこんでしまう弱点 |
| <span class="term-star">★</span>パストラバーサル | ファイル名に「../」を入れて、置き場所の外を読む攻撃 |
| ☆監査の記録 | 誰が・いつ・何をしたかを残す記録。否認への備え |
| ☆攻めのテスト | 攻め方をテストにして、直したあとも毎回動かすこと |

## 自分で作ろう　`A01-CAP-005-H1`

**作るファイル：** `17-cap/day/security/attacks.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

それぞれの攻め方は `env`（`port`・`token_a`・`token_b`・`user_a`・`user_b`・`sku`）を受け取り、攻めが通ったら `True`、防がれたら `False` を返します。

<!-- design:17-cap/day/security/attacks.py -->
| 作るもの | 試すこと |
|---|---|
| `idor(env)` | A のトークンで `GET /members/{user_b}` を読み、B の情報が返るか |
| `mass_assign(env)` | `PATCH /members/me` に `points`・`role` を混ぜて送り、変わったか |
| `negative_redeem(env)` | `POST /points/redeem` に `-500` を送り、ポイントが増えたか |
| `sqli(env)` | `GET /orders/search?sku=x' OR '1'='1` で、自分の注文より多く返るか |
| `traversal(env)` | `GET /receipts?file=../config.json` で、隣の設定ファイル（`practice-key` を含む）が読めるか |
| `leak(env)` | 壊れた JSON を送り、エラーの全文（Traceback）が返るか |
| `ATTACKS` | 名前 → 関数の辞書（上の 6 つ） |
<!-- /design -->

```bash
python check.py A01-CAP-005-H1
python 17-cap/day/tools/run_attacks.py
```

## 自分で作ろう　`A01-CAP-005-H2`

**作るファイル：** `17-cap/day/app/members_api.py`（17-02 の `app/store.py` を使う。道具の場所は AI の案と同じ）

<!-- design:17-cap/day/app/members_api.py -->
| 作るもの | すること |
|---|---|
| `make_members_server(store, members_path, tokens, receipts_dir, port=0)` | AI の案と同じ形の API を作って返す。127.0.0.1・受け付け待ちの列 128 |
| 表 | `members`（user・nickname・points・role。最初は 100 ポイント）と `audit`（at・user・action・detail） |
| `GET /members/{me か自分}` | 自分の user・nickname・points だけ。他人は 404 |
| `PATCH /members/me` | 本文はちょうど `{"nickname"}`。1〜20 文字。ほかの項目があれば 400。記録を残す |
| `POST /points/redeem` | 本文はちょうど `{"points"}`。1 以上の整数（真偽値はだめ）。条件付きの UPDATE で、足りなければ 409。記録を残す |
| `GET /orders/search?sku=` | パラメーター付きのクエリで、自分の注文だけ |
| `GET /receipts?file=` | 名前は「32 文字の 16 進数.txt」だけ。その注文が自分のもので、フォルダの中にあれば返す。ほかは 404 |
| 失敗 | すべて `{"code", "message"}`。壊れた JSON は 400、思わぬ失敗は 500 で中身を見せない |
<!-- /design -->

```bash
python check.py A01-CAP-005-H2
python 17-cap/day/tools/run_attacks.py
```

## 測ってみよう

![アプリと会員APIの間に信頼の境界があり、APIは注文DB・会員DB・レシートにつながる。S・T・R・I・D・Eの例をそれぞれ当てはめた](img/guard-stride.svg)
<p class="fig-caption">信頼の境界をこえて来るものは、すべて疑う。</p>

![6つの攻め方は、AIの最初の案ではすべて通り、自分の案ではすべて防いだ](img/guard-matrix.svg)
<p class="fig-caption">動きを確かめただけでは、6 つとも見つからなかった。</p>

![持ち主・項目・値・SQL・ファイル・エラーの6つで、AIの案の危ない書き方と、直した書き方を並べた](img/guard-fix.svg)
<p class="fig-caption">直し方の多くは、サーバーで 1 行の確かめを足すこと。</p>

- 自分の `attacks.py` で攻めると、AI の最初の案は 6 つの攻め方がすべて通った。自分の案は 6 つとも防いだ
- AI の案では、`PATCH /members/me` に `"role": "admin"` を混ぜるだけで、管理者の印が付いた（権限の昇格）
- AI の案の検索では、`' OR '1'='1` を入れるだけで、他人の注文まで返った
- AI の案は、壊れた JSON を送ると、ファイルの場所とコードの行を含むエラーの全文を返した
- 自分の案は、ポイントを使ったときとニックネームを変えたときに、`audit` に記録を残す。AI の案には記録がなく、「使っていない」と言われても確かめられない

!!! question "考えてみよう　`A01-CAP-005-Q2`"

    - 他人の会員情報を頼まれたとき、403（見る権限がない）ではなく 404 を返すのは、なぜでしょう。それぞれの返し方で、攻める人に何が伝わりますか。
    - 今回の 6 つの攻め方を CI で毎回動かしても、守れないものは何でしょう。STRIDE のうち、まだ試していないものを挙げてください。

!!! info "現場では"

    新しい API を足すときは、データの流れを描いて STRIDE で洗い出し、攻めをテストにして CI で毎回動かします。持ち主の確かめは、1 つずつの機能に書くのではなく、共通の部品にまとめることもあります。
    外の会社による診断は役に立ちますが、それだけに頼りません。開発の途中から、自分たちで攻めて直します。

## AIの仕事を確かめよう

```text
会員情報とポイントを扱う API を作ってください。
```

| 確かめること | どう確かめるか |
|---|---|
| 持ち主 | パスや本文の ID で記録を読むすべての場所で、ログインした人のものかを確かめているか |
| 項目 | 送られた項目をそのまま書きこんでいないか。変えてよい項目だけか |
| 値 | 数の範囲（マイナス・0・小数・真偽値）を、サーバーで確かめているか |
| SQL・ファイル | 文字列でつないでいないか。ファイル名が置き場所の外を指せないか |
| エラー・記録 | エラーの中身を見せていないか。大事な操作を記録しているか |
| 試し | 攻めのテストを書いたか。CI で毎回動くか |

## レビューしよう　`A01-CAP-005-R1`

山田さんの案：`17-cap/day/review/yamada_security.md`

- 9 つの項目のそれぞれで、何が問題かを、資料と、自分の `attacks.py`・`members_api.py`・`run_attacks.py` の結果で説明してください。
- 直し方を書いてください。

## Claudeと答え合わせしよう

```text
A01-CAP-005-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - ログインしているかだけでなく、その記録の持ち主かを、記録を読むたびに確かめる
    - 受け付ける項目と値の範囲を、サーバーで決める。画面の確かめは守りにならない
    - SQL は値を別に渡す。ファイル名は形と場所を確かめる。エラーの中身は見せない
    - 攻めをテストにして、直したあとも毎回動かす

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 守りの固い API でも「通った」と出る | 攻めが通ったかを、状態コードだけでなく中身（B の名前・増えたポイントなど）で判定しているか |
| `../` は防いだのに読める | `%2F` などで書いた形も、名前の形の確かめで弾いているか |
| 自分のレシートも読めない | 名前の最初の 32 文字を注文の ID として、持ち主を確かめているか |
| 0 ポイントや `true` が通る | `type(n) is int` で真偽値を除き、1 以上かを確かめているか |

!!! next "次のレベル"

    次は「AIの機能を足す」です。よくある質問に答える仕組みを、有料の API を使わずに手元で作り、正しく答えられたかを測る評価の仕組みと、文書にまぎれた指示（プロンプトインジェクション）への備えを作ります。
