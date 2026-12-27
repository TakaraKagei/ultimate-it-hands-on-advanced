---
id: A01-SEC-003
title: 暗号を正しく使う
level: 上級
area: セキュリティ
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
  cryptography: "51.0.1"
sources:
  - title: "OWASP Cheat Sheet Series：Cryptographic Storage"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html"
  - title: "OWASP Cheat Sheet Series：Password Storage"
    url: "https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html"
  - title: "cryptography：Authenticated encryption（AESGCM）"
    url: "https://cryptography.io/en/latest/hazmat/primitives/aead/"
  - title: "Python：hashlib（scrypt・pbkdf2_hmac）"
    url: "https://docs.python.org/3/library/hashlib.html"
  - title: "Python：secrets"
    url: "https://docs.python.org/3/library/secrets.html"
  - title: "Python：hmac（compare_digest）"
    url: "https://docs.python.org/3/library/hmac.html"
---

# 暗号を正しく使う

## このページでできるようになること

- 自作の暗号（XOR・nonce を使い回す CTR・ECB・salt のないハッシュ）を、攻撃者の立場で実際に破り、どこが弱いかを説明できる
- 認証付きの暗号（AES-GCM）と封筒暗号で、データを暗号化・鍵の交換ができるプログラムを作れる
- パスワードを scrypt で保存し、古いハッシュからログインのときに移せる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `11-sec/03-crypto/app/homemade.py` | 最初からある。山田さんの自作の暗号（わざと穴を残してある） |
| `11-sec/03-crypto/app/fixed.py` | 最初からある。黒田さんが直した版 |
| `11-sec/03-crypto/data/` | 最初からある。架空の会員 200 人の暗号化したデータ・攻撃者が知っている自分の平文（`me.json`）・単語の表 |
| `11-sec/03-crypto/tools/crypto_lab.py` | 最初からある。攻撃を試し、直した版と比べる |
| `11-sec/03-crypto/fixtures/crypto_measured.json` | 最初からある。試した結果 |
| `11-sec/03-crypto/review/yamada_crypto_plan.md` | 最初からある。山田さんの直し方（`A01-SEC-003-R1`で調べる） |
| `11-sec/03-crypto/vault.py` | 自分で作る（`A01-SEC-003-H1`） |
| `11-sec/03-crypto/passwords.py` | 自分で作る（`A01-SEC-003-H2`） |

!!! tip "使うパッケージ"

    このレッスンから `cryptography` を使います。リポジトリのいちばん上のフォルダで、仮想環境を有効にしてから `pip install -r requirements.txt` をもう一度実行してください。

## 案件の場面

!!! case "相談　会員データの「暗号化」、自分で作りました"

    **山田さんより：**
    会員の電話番号とクーポンは、自分で作った暗号で守っています。中身は読めない文字になっているので、漏れても大丈夫です。パスワードも SHA-256 にしてあります。

    **黒田さん（セキュリティ）より：**
    「読めない文字に見える」と「安全」は違います。攻撃者が自分で会員登録すると、自分の平文と暗号文がそろいます。そこから何が分かるか、試してみましょう。

    **北村CTOより：**
    暗号は自作しない、がうちの決まりです。何に置きかえるかと、鍵をどう管理するかまで決めてください。

## まずイメージをつかもう

!!! analogy "例えると"

    大事な券を、箱にしまって預かります。

    - 手作りの木の箱をひもで縛っただけでは、ほどいて中の券を入れかえられ、元に戻されると気づけない（暗号化だけで、改ざんの確認がない）
    - 工場で作った金属の箱に、破るとすぐ分かる封をする（認証付きの暗号）。封には「どの棚の箱か」も書いておき、別の棚へ移されたら気づく（AAD）
    - 箱の鍵は、さらに大きな金庫にしまう（封筒暗号）。金庫の鍵を変えるときは、小さな鍵を入れかえるだけで、箱は開けない

    **例えが合わないところ：** 本物の封は、見れば破れているか分かります。暗号の「封」（タグ）は、鍵を持った人がプログラムで確かめないと分かりません。確かめずに中身を使えば、封がないのと同じです。

![手作りの木の箱は、ひもをほどけば中の券を入れかえられる。右は封のある金属の箱と、鍵をしまう金庫](img/crypto.webp)
<p class="fig-caption">隠すだけでは足りない。書きかえを見つける封と、鍵のしまい方まで決めて、はじめて守れる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 共通鍵の暗号 | 暗号化と復号に同じ鍵を使う。AES が代表 |
| ハッシュ | どんな長さのデータからも、決まった長さの値を作る。元には戻せない。SHA-256 が代表 |
| XOR | ビットごとに「違えば 1」。同じ値で2回 XOR すると元に戻る |
| 乱数 | 鍵や nonce は、予想できない乱数で作る。Python では `secrets` か `os.urandom` を使い、`random` は使わない |
| HMAC | 鍵とハッシュで作る印。鍵を知らない人は、正しい印を作れない |

### 自作の暗号の4つの弱さ

![XORの電話番号は200人全部が読め、クーポンは割引95%に書きかえられ、パスワードは122人分がすぐ戻り、索引は約40秒で総当たりできた。直した版では防げた](img/crypto-attacks.svg)
<p class="fig-caption">攻撃者が使ったのは、自分で会員登録して知った「自分の平文」だけ。</p>

| 弱さ | 何が起きるか |
|---|---|
| 鍵の流れが毎回同じ（XOR・nonce を使い回す CTR） | 平文と暗号文を1組知れば、鍵の流れが分かり、ほかの暗号文も読める |
| 認証がない（CTR・CBC だけ・ECB） | 鍵を知らなくても、暗号文のビットを変えて、平文の決まった所を書きかえられる |
| ECB | 同じ平文のブロックは、同じ暗号文になる。何が同じかが漏れる |
| 速いハッシュ・salt なし | 単語の表を1回作れば全員に使える。同じパスワードの人は同じ値になる |

OWASP の Cryptographic Storage Cheat Sheet は、AES（できれば 256 ビットの鍵）を、認証付きのモード（GCM か CCM が第一）で使うよう勧めています。ECB は、ごく特別な場合のほかは使わない、としています。

### 認証付きの暗号（AES-GCM）

![AES-GCMはnonce・暗号文・タグからなり、AADもタグで確かめる。自分のクーポンは通り、書きかえと他人のクーポンの付けかえは拒否された](img/crypto-gcm.svg)
<p class="fig-caption">タグが合わなければ、中身を1文字も使わない。</p>

- **nonce**：1回だけ使う値。`cryptography` のドキュメントは、同じ鍵で nonce を使い回さないよう、強く注意しています。12 バイト（96 ビット）が NIST の勧める長さです
- **タグ**：暗号文と AAD から作る16バイトの印。復号のときに合わなければ、`InvalidTag` になります
- **AAD**（関連データ）：暗号化はしないが、タグで確かめるデータ。会員の id を入れると、暗号文を別の会員の行へ移しても開けなくなります

### パスワードの保存

暗号化ではなく、遅いハッシュで保存します。OWASP の Password Storage Cheat Sheet の勧めは、次の順です。

| 方式 | OWASP の例 |
|---|---|
| Argon2id | 19 MiB・2 回・並列 1 |
| scrypt（Argon2id がないとき） | N=2^17（128 MiB）・r=8・p=1 |
| bcrypt | 古いシステムだけ |
| PBKDF2-HMAC-SHA256（FIPS-140 が要るとき） | 60 万回 |

salt は1人ずつ別にします。SHA-256 のような速いハッシュは、パスワードの保存に向かない、とも書いています。このレッスンでは、Python の標準の `hashlib.scrypt` を使います。

### 鍵の管理

![KEKが会員ごとのDEKを包み、DEKが中身を暗号化する。鍵の交換では、200件で書きかえが19,200バイトの包み直しと、824,800バイトのやり直しを比べた](img/crypto-envelope.svg)
<p class="fig-caption">KEK は別の所に置き、変えるときは DEK を包み直すだけ。</p>

OWASP は、データを暗号化する鍵（DEK）と、DEK を暗号化する鍵（KEK）を分け、KEK を DEK と別に置くよう勧めています（封筒暗号）。鍵をコードに書かない、バージョン管理に入れない、環境変数にもなるべく置かない、とも書いています。

!!! question "考えてみよう　`A01-SEC-003-Q1`"

    - 自作の版のクーポンは AES で暗号化されていました。それでも割引を 95% に書きかえられたのはなぜですか。「隠す」と「書きかえられない」の違いで説明してください。
    - 山田さんは「GCM の nonce は会員番号にすれば重ならない」と言います。クーポンを出し直すとき、何が起きますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>認証付きの暗号（AEAD） | 中身を隠すのと同時に、書きかえや付けかえを見つける暗号。AES-GCM が代表 |
| <span class="term-star">★</span>nonce | 同じ鍵で1回だけ使う値。使い回すと、鍵の流れが同じになる |
| <span class="term-star">★</span>salt | パスワードごとに変える乱数。同じパスワードでも違うハッシュにし、表を使い回させない |
| <span class="term-star">★</span>封筒暗号 | データの鍵（DEK）を、鍵を包む鍵（KEK）で暗号化して保存するやり方 |
| ☆AAD | 暗号化しないが、タグで確かめる関連データ |
| ☆ECB | ブロックを1つずつ同じ鍵で暗号化するモード。同じ平文は同じ暗号文になる |
| ☆ブラインドインデックス | 暗号化した値を探すための、鍵付きの HMAC の索引 |

## 自分で作ろう　`A01-SEC-003-H1`

**作るファイル：** `11-sec/03-crypto/vault.py`（作業フォルダ`1-workspace`の中。`cryptography` の `AESGCM` と `secrets` を使う）

<!-- design:11-sec/03-crypto/vault.py -->
| 作るもの | すること |
|---|---|
| `new_key()` | 32 バイトの鍵（`secrets.token_bytes`） |
| `seal(key, plaintext, aad)` | 毎回ランダムな 12 バイトの nonce ＋ 暗号文とタグ（どれも bytes） |
| `unseal(key, blob, aad)` | 平文。改ざん・鍵違い・aad 違い・短すぎるときは `ValueError` |
| `encrypt_record(keyring, kid, record_id, text)` | `{"kid", "dek", "data"}`。新しい DEK で中身を（aad は record_id）、DEK を `keyring[kid]` で（aad は `"dek:" + record_id`）封をする。dek と data は base64 の文字列 |
| `decrypt_record(keyring, rec, record_id)` | 中身の文字列 |
| `rotate(keyring, new_kid, records)` | `{id: rec}` の DEK を `keyring[new_kid]` で包み直した新しい辞書。data は変えない。すでに new_kid のものはそのまま |
| `keystream_attack(known_ct, known_pt, target_ct)` | 同じ鍵の流れの暗号文を、知っている1組から読む（読めるのは重なる長さまで） |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-SEC-003-H1
```

## 自分で作ろう　`A01-SEC-003-H2`

**作るファイル：** `11-sec/03-crypto/passwords.py`（`hashlib.scrypt` と `hmac` を使う）

<!-- design:11-sec/03-crypto/passwords.py -->
| 作るもの | すること |
|---|---|
| `hash_password(pw, n=2**17, r=8, p=1, salt=None)` | `"scrypt$n$r$p$salt$hash"`（salt と hash は base64。hash は 32 バイト）。salt がなければ 16 バイトの乱数。`maxmem` は足りるように渡す |
| `parse(stored)` | `{"alg": "scrypt", "n", "r", "p", "salt", "hash"}`。16進64文字なら `{"alg": "sha256", "hash"}`。どちらでもなければ `ValueError` |
| `verify(pw, stored)` | 合っていれば True（`hmac.compare_digest` で比べる。古い sha256 も確かめる） |
| `needs_rehash(stored, n, r, p)` | sha256 か、n・r・p のどれかが決めた値より小さければ True |
| `login(pw, stored, n, r, p)` | `(合っているか, 保存し直す値か None)` |
| `crack_legacy(stored_list, words)` | sha256 の行だけを単語の表で戻す。`{行の番号: 単語}` |
| `attack_cost(stored_list, n_words)` | 全員に n_words 語を試すハッシュの計算の回数。sha256 の行は全部で n_words 回、scrypt の行は1行ごとに n_words 回 |
<!-- /design -->

```bash
python check.py A01-SEC-003-H2
```

## 測ってみよう

```bash
python 11-sec/03-crypto/tools/crypto_lab.py
```

攻撃者は、自分で会員登録した会員 m0007 です。知っているのは、自分の電話番号とクーポンの平文（`data/me.json`）と、会員 200 人の暗号化したデータだけです。データはすべて架空で、外には何も送りません。

| 試したこと | 自作の版 | 直した版 |
|---|---|---|
| 自分の電話番号の平文と暗号文から鍵の流れを取り、全員に当てる | 200 人全員の番号が読めた。鍵の流れの頭は `komorebi2026`（鍵そのもの） | 読めたのは自分の 1 件だけ |
| 自分のクーポンの「15」を、鍵なしで「95」に書きかえる | 割引 95% で受け付けた | タグが合わず拒否 |
| 自分のクーポンの鍵の流れで、ほかの人のクーポンを読む | 200 枚すべて読めた | 読めない（nonce が毎回違う） |
| ほかの会員のクーポンを、自分の id で使う | （試していない） | AAD が違うので拒否 |
| パスワードを ECB で暗号化した場合 | 200 人で 195 種類。同じパスワードの人は同じ暗号文 | GCM では 200 種類 |
| 1000 語の表で SHA-256 のパスワードを当てる | 122 人分が 0.3 ミリ秒で戻った。同じハッシュの組が 5 つ | scrypt は 1 回 0.177 秒。全員に試すと約 9.8 時間（推定） |
| 電話番号の SHA-256 の索引を総当たり | 「090-75」で始まる 100 万通りを 0.41 秒で調べ、3 人とも見つけた。090 全部でも約 39 秒（推定） | 鍵付きの HMAC なので、鍵がないと比べる値を作れない |
| 鍵の交換（200 件・1 件 4 KB） | — | 包み直しは 19,200 バイト・0.5 ミリ秒、やり直しは 824,800 バイト・1.4 ミリ秒 |

![SHA-256でsaltなしなら0.3ミリ秒で122人分が戻った。scryptでは1人に約3分、200人で約10時間かかる推定](img/crypto-password.svg)
<p class="fig-caption">目盛りは10倍ずつ。salt と遅いハッシュで、攻撃の手間が桁で変わる。</p>

時間は、このパソコンの Python で測ったものです。攻撃者は GPU などで、もっと速く計算できます。大事なのは「何倍違うか」と「1人ずつやり直しになるか」です。

!!! question "考えてみよう　`A01-SEC-003-Q2`"

    - scrypt の1回は 0.177 秒でした。ログインが混む時間に、1 秒に 100 人がログインしたら、サーバーはどうなりますか。N を大きくするほど安全、と言い切れますか。
    - ログインのときに移すやり方では、ずっとログインしない人のハッシュは SHA-256 のまま残ります。どうしますか。

!!! info "現場では"

    鍵は、クラウドの鍵の管理の仕組み（AWS KMS・Google Cloud KMS など）に KEK を置き、アプリは DEK を包んでもらう・ほどいてもらうだけにします。KEK を使った記録が残り、鍵の交換も仕組みに任せられます。
    パスワードは、フレームワークの仕組み（Argon2id や scrypt に対応したもの）を使い、保存の形にアルゴリズムと設定を入れて、設定を上げたらログインのときに移します。暗号のコードは自作せず、`cryptography` のような広く使われているライブラリの、高いレベルの使い方を選びます。

## AIの仕事を確かめよう

```text
会員の電話番号を Python で暗号化して DB に保存するコードを書いてください。
あとで電話番号で検索もしたいです。
```

| 確かめること | どう確かめるか |
|---|---|
| 認証付きの暗号か | AES-GCM などを使っているか。ECB・CBC だけ・XOR になっていないか |
| nonce の作り方 | 毎回ランダムか。固定や、会員番号のような使い回しになりうる値ではないか |
| AAD を使っているか | 暗号文を別の行に移したとき、開けなくなるか。自分の `vault.py` と同じ試しをする |
| 検索の索引 | 電話番号の SHA-256 をそのまま保存していないか。鍵付きの HMAC か |
| 鍵の置き場所 | コードに鍵を書いていないか。どこに置き、どう交換するかが書いてあるか |

## レビューしよう　`A01-SEC-003-R1`

山田さんの直し方：`11-sec/03-crypto/review/yamada_crypto_plan.md`

- 9 つの項目のそれぞれで、何が問題かを、自分の `vault.py`・`passwords.py` と試した結果を使って説明してください。
- 正しい直し方の一覧を書いてください。

## Claudeと答え合わせしよう

```text
A01-SEC-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 暗号は自作しない。AES-GCM のような認証付きの暗号を、広く使われているライブラリで使う
    - nonce は同じ鍵で使い回さない。使い回すと、平文を1つ知るだけでほかも読める
    - タグが合わなければ中身を使わない。AAD で「どの行のデータか」も結びつける
    - パスワードは遅いハッシュ（Argon2id・scrypt）と1人ずつの salt。古いハッシュはログインのときに移し、残りも計画を立てて片づける
    - 鍵は DEK と KEK に分け、KEK はコードや Git の外に置く。交換は DEK の包み直しで済む

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `ModuleNotFoundError: cryptography` | 仮想環境を有効にして、`pip install -r requirements.txt` をもう一度実行したか |
| `unseal` で `InvalidTag` がそのまま出る | `cryptography.exceptions.InvalidTag` を受けて `ValueError` にしているか |
| `hashlib.scrypt` で `memory limit exceeded` | `maxmem` を渡したか。N=2^17・r=8 なら 128 MiB より少し多く要る |
| `rotate` のあと、古い kid のレコードが開けない | 包み直したときの aad が、`encrypt_record` と同じ `"dek:" + record_id` か |
| `crack_legacy` が遅い | 単語ごとに全員と比べていないか。表（辞書）を1回だけ作る |

!!! next "次のレベル"

    次の `A01-SEC-004` では、認可を設計します。店長が他店のデータを見られる問題を、役割（RBAC）・属性（ABAC）・関係による認可で直し、漏れを試して確かめます。
