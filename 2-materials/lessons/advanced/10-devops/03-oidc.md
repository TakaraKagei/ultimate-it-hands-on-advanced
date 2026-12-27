---
id: A01-DEVOPS-003
title: 鍵を持たずにつなぐ（OIDC と短い資格情報）
level: 上級
area: DevOps
required: true
time_min: 180
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  docker: "29"
  python: "3.14"
  openssl: "3.5（コンテナの中）"
sources:
  - title: "GitHub Docs：OpenID Connect"
    url: "https://docs.github.com/en/actions/concepts/security/openid-connect"
  - title: "GitHub Docs：Amazon Web Services での OpenID Connect の設定"
    url: "https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws"
  - title: "AWS IAM：OIDC のためのロールを作る"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html"
  - title: "RFC 7518：JSON Web Algorithms（3.3 RS256）"
    url: "https://www.rfc-editor.org/rfc/rfc7518#section-3.3"
  - title: "RFC 7519：JSON Web Token"
    url: "https://www.rfc-editor.org/rfc/rfc7519"
  - title: "RFC 8725：JWT のベストプラクティス"
    url: "https://www.rfc-editor.org/rfc/rfc8725"
---

# 鍵を持たずにつなぐ（OIDC と短い資格情報）

## このページでできるようになること

- JWT（RS256）を、ライブラリを使わずに確かめ、openssl と同じ判定を出せる
- 危ないトークン（期限切れ・別の相手・書きかえ・`alg: none`・方式のすりかえ）を、なぜ断るのか説明できる
- 信頼ポリシーの `sub` と `aud` の条件で、使えるリポジトリとブランチを絞れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/03-oidc/app/idp.py`・`sts.py` | 最初からある。トークンを発行する側と、受け取る側（openssl で署名を確かめる） |
| `10-devops/03-oidc/tools/oidc_lab.py` | 最初からある。コンテナで発行・受け取りを動かし、14 のトークンを記録する |
| `10-devops/03-oidc/fixtures/tokens.json`・`roles.json` | 最初からある。トークン・公開鍵・openssl の判定と、練習用の信頼ポリシー |
| `10-devops/03-oidc/tools/naive_verify.py` | 最初からある。山田さんの確かめ方（危ない見本） |
| `10-devops/03-oidc/tools/oidc_report.py` | 最初からある。自分の確かめ方で、全部のトークンを調べる |
| `10-devops/03-oidc/review/yamada_oidc.md` | 最初からある（`A01-DEVOPS-003-R1`で調べる） |
| `10-devops/03-oidc/jwt_verify.py` | 自分で作る（`A01-DEVOPS-003-H1`） |
| `10-devops/03-oidc/trust.py` | 自分で作る（`A01-DEVOPS-003-H2`） |

## 案件の場面

!!! case "相談　漏れたアクセスキー"

    **黒田さん（セキュリティの診断）より：**
    公開していたリポジトリの古いコミットに、クラウドのアクセスキーが残っていました。期限のない鍵なので、作り直すまで誰でも使えます。

    **北村CTOより：**
    CI に長く使える鍵を置くのをやめます。ジョブのたびに発行者から「身分証」（トークン）をもらい、クラウドで短い鍵と交換する OIDC にします。受け取る側が何を確かめているのかを、自分で作って理解しましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    合鍵を配っておくと、1本落としただけで、誰でも入れてしまいます。

    - かわりに、配達の人は会社が発行した写真付きの札（トークン）を見せる
    - 裏口の守衛は、会社の見本（公開鍵）と照らして本物かを確かめ、名前と行き先（sub・aud）と期限を見て、すぐ使えなくなる入館券（短い資格情報）を渡す
    - 札に「確かめなくてよい」と書いてあっても、守衛は信じない（`alg: none`）

    **例えが合わないところ：** 本物の札は、見た目では偽物と区別できません。数学（RSA の署名）で、発行者の秘密鍵を持っている人しか作れないことを確かめます。

![左では店員が落とした大きな鍵を怪しい人が拾い、箱には同じ合鍵が並ぶ。右では配達の人が裏口で写真付きの札を見せ、短い時間だけ使える紙の券を受け取る](img/oidc.webp)
<p class="fig-caption">落とすと困る鍵を持たない。札を見せて、短い券をもらう。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 公開鍵の署名 | 秘密鍵で署名し、公開鍵で確かめる。公開鍵を持っていても、署名は作れない（11章・初級） |
| ハッシュ | 中身が1ビットでも変わると、まったく違う値になる |
| Base64URL | バイト列を、URL に使える文字で表す書き方（`+/` のかわりに `-_`、終わりの `=` は省く） |
| IAM のロールと信頼ポリシー | ロールを「誰が使えるか」を決めるのが信頼ポリシー（09章の 02） |

### JWT の形

JWT は、`ヘッダー.中身.署名` の 3 つを Base64URL で書いて、`.` でつないだものです。

- **ヘッダー**：方式（`alg`）と、どの鍵か（`kid`）
- **中身**（claim）：発行者 `iss`・相手 `aud`・主体 `sub`・期限 `exp`・使い始め `nbf` など
- **署名**：`ヘッダー.中身` のバイト列への署名

RFC 7518 では、RS256 は「SHA-256 を使う RSASSA-PKCS1-v1_5」で、鍵は 2048 ビット以上でなければなりません。確かめ方は、署名を公開鍵の e 乗して n で割った余りが、`00 01 FF…FF 00 DigestInfo ハッシュ` の形になるかを見ます。

![署名をe乗した256バイトを正しい形と比べた図。正しい署名は全部一致、書きかえた中身はハッシュだけ違い、ほかの鍵の署名はほとんど違う](img/oidc-rsa.svg)
<p class="fig-caption">中身を書きかえると、最後の 32 バイト（ハッシュ）が合わなくなる。</p>

### 受け取る側が確かめること

| 確かめること | 決まり |
|---|---|
| 方式 | RFC 8725 では、ライブラリは、使う方式を呼ぶ側が決められるようにしなければならない。`alg: none` を信じて、署名を確かめずに通してしまうライブラリがあった |
| 期限 | RFC 7519 では、今の時刻は `exp` より前でなければならない。`nbf` 以降でなければならない。時計のずれのために、ふつう数分以内の余裕を持ってよい |
| 相手 | `aud` があり、自分がその中にいなければ、拒否しなければならない |

### GitHub と AWS の OIDC

- GitHub の文書では、トークンを取るジョブには `permissions` の `id-token: write` が要る。発行者は `https://token.actions.githubusercontent.com`
- `sub` の形の例。ブランチは `repo:octo-org/octo-repo:ref:refs/heads/octo-branch`。環境は `repo:octo-org/octo-repo:environment:prod`。文書によると、2026 年 7 月 15 日より後に作ったリポジトリでは、形が変わる。持ち主とリポジトリの ID を含む、変わらない形になる。条件を書く前に、実際のトークンの `sub` を確かめる
- AWS の `aud` は、公式のアクションを使うなら `sts.amazonaws.com`。信頼ポリシーの条件のキーは `token.actions.githubusercontent.com:aud` と `token.actions.githubusercontent.com:sub`
- AWS の文書では、`sub` を組織やリポジトリに絞らないと、自分の管理していないリポジトリの GitHub Actions がロールを使えてしまう、と注意している。IAM は、値が `*` だけの条件を作らせない

![長く使える鍵とOIDCの流れの比較。OIDCでは発行者のトークンをSTSが公開鍵で確かめ、短い鍵と交換する](img/oidc-flow.svg)
<p class="fig-caption">CI に置くのは鍵ではなく、トークンをもらう権限（id-token: write）だけ。</p>

!!! question "考えてみよう　`A01-DEVOPS-003-Q1`"

    - `hs256_confusion` のトークンは、公開鍵を HMAC の鍵にして作りました。山田さんの確かめ方（`naive_verify.py`）では通り、自分の `verify` では断ります。なぜ公開鍵で「署名」が作れてしまったのですか。
    - `tampered` は、署名は本物のまま、中身だけを書きかえました。署名を e 乗した結果のどこが合わなくなりましたか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>OIDC（OpenID Connect） | 発行者が署名したトークンで、身元を伝える仕組み。CI からクラウドへ、鍵を持たずにつなぐのに使う |
| <span class="term-star">★</span>JWT | `ヘッダー.中身.署名` の形のトークン |
| <span class="term-star">★</span>信頼ポリシー | ロールを使える相手と条件を決める IAM のポリシー |
| ☆JWKS | 発行者の公開鍵の一覧。`kid` で鍵を選ぶ |
| ☆短い資格情報 | 期限の短い鍵。漏れても、すぐ使えなくなる |
| ☆鍵のローテーション | 鍵を定期的に作り直し、古いものを使えなくすること |

## 自分で作ろう　`A01-DEVOPS-003-H1`

**作るファイル：** `10-devops/03-oidc/jwt_verify.py`（作業フォルダ`1-workspace`の中）

<!-- design:10-devops/03-oidc/jwt_verify.py -->
| 作るもの | すること |
|---|---|
| `b64u_decode(s)`・`decode(token)` | Base64URL を戻す（足りない `=` を足す）・`(ヘッダー, 中身, 署名する部分, 署名)`。3 つに分かれなければ ValueError |
| `jwk_key(jwk)` | JWK の `n`・`e` を整数に |
| `rsa_verify(n, e, msg, sig)` | 署名の長さが鍵と同じか。署名 ^ e mod n を鍵の長さのバイト列にし、`00 01 FF…FF 00 DigestInfo SHA-256(msg)` と一致するか |
| `verify(token, jwks, now, issuer, audience, algs, leeway, min_bits)` | 確かめる順に malformed・alg・kid・key_size・signature・iss・aud・exp・nbf。通れば `(True, "ok")` |
<!-- /design -->

DigestInfo（SHA-256）の前半は、決まった 19 バイト `3031300d060960864801650304020105000420`（16 進）です。

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DEVOPS-003-H1
```

## 自分で作ろう　`A01-DEVOPS-003-H2`

**作るファイル：** `10-devops/03-oidc/trust.py`

<!-- design:10-devops/03-oidc/trust.py -->
| 作るもの | すること |
|---|---|
| `like(pattern, value)` | StringLike（`*` は 0 文字以上、`?` は 1 文字） |
| `cond_ok(op, key, values, claims)` | `token.actions.githubusercontent.com:<claim>` のキー。値のどれかに合えば True。claim がなければ False |
| `can_assume(policy, claims)` | Allow・Federated が GitHub の発行者・アクションが `sts:AssumeRoleWithWebIdentity`・条件が全部合う文があるか |
| `warnings(policy)` | `no_aud`・`no_sub`・`sub_any_repo`（ほかの人のリポジトリにも合う） |
| `exposure_hours(leak_at, expires_at, rotate_every, created_at, revoked_at)` | 漏れた鍵が使える時間。期限・次の作り直し・取り消しの、いちばん早いものまで |
<!-- /design -->

```bash
python check.py A01-DEVOPS-003-H2
```

## 測ってみよう

```bash
python 10-devops/03-oidc/tools/oidc_lab.py      # 測り直したいとき（鍵は毎回新しく作る）
python 10-devops/03-oidc/tools/oidc_report.py
```

`oidc_lab.py` は、発行者のコンテナで、openssl を使って 2048 ビットの RSA の鍵を作ります。14 種類のトークンを本当に署名して発行し、受け取る側のコンテナが openssl で署名を確かめます。

![14のトークンの判定の表。opensslの署名の判定と自分の確かめが一致し、山田さんのロールはほかの人のリポジトリのトークンでも使える](img/oidc-table.svg)
<p class="fig-caption">署名が正しくても、期限・相手・発行者で断る。山田さんのロールは、ほかの人のリポジトリ（other_repo）でも使えてしまう。</p>

| 調べたこと | 結果 |
|---|---|
| 署名の判定 | 署名を確かめた 12 個すべてで、自分の `rsa_verify` と openssl が一致 |
| 自分の `verify` | 通すのは 6 個（期限を 30 秒過ぎた `leeway` は、余裕 60 秒の中なので通す）。断るのは 8 個 |
| 山田さんの確かめ方 | `alg_none` と `hs256_confusion` を通してしまう |
| 山田さんのロール（`repo:*`） | `other_repo`（attacker/shop）でも使える |
| 漏れたときに使える時間 | 1 年ごとに作り直すアクセスキー（100 日目に漏れた）：6360 時間。1 時間の短い資格情報（15 分目）：0.75 時間 |

!!! question "考えてみよう　`A01-DEVOPS-003-Q2`"

    - 本番のデプロイのロールの `sub` を、ブランチ（`ref:refs/heads/main`）ではなく環境（`environment:prod`）で絞ると、何がよくなりますか。GitHub の環境で設定できる守りと合わせて考えてください。
    - 発行者が鍵を k1 から k2 に作り直すとき、受け取る側が困らないためには、JWKS をどう扱えばよいですか。`rotated_k2` の結果を使って説明してください。

!!! info "現場では"

    CI からクラウドへは、OIDC で短い資格情報を使い、長く使える鍵は置きません。信頼ポリシーは、リポジトリと環境（またはブランチ）まで絞り、`aud` も確かめます。
    トークンを自分で確かめる場面では、方式を決めうちにし、期限・相手・発行者を必ず確かめます。どうしても長く使う秘密が残るときは、作り直しの手順を自動にし、新旧の鍵が一緒に使える期間を短く決めます。

## AIの仕事を確かめよう

```text
Python で JWT を確かめるコードを書いてください。
GitHub Actions の OIDC のトークンを受け取ります。
```

| 確かめること | どう確かめるか |
|---|---|
| 方式を決めうちにしているか | ヘッダーの `alg` をそのまま使っていないか。`alg_none`・`hs256_confusion` を渡して断るか |
| 期限・相手・発行者を確かめるか | `expired`・`wrong_aud`・`fake_iss` を渡して断るか |
| `sub` の条件を絞っているか | 信頼ポリシーの例が `repo:*` のような広い条件になっていないか |
| 動かして確かめたか | このレッスンの 14 のトークンで、自分の `verify` と結果を比べる |

## レビューしよう　`A01-DEVOPS-003-R1`

山田さんの案：`10-devops/03-oidc/review/yamada_oidc.md`

- 6つの項目それぞれの問題と、それで起きることを書いてください。根拠には、実験の結果と自分の関数の結果を使います。
- 直した案（接続の方法・信頼ポリシー・トークンの確かめ方・残る秘密の扱い）を書いてください。

## Claudeと答え合わせしよう

```text
A01-DEVOPS-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - CI には鍵を置かず、OIDC のトークンを短い資格情報と交換する
    - 受け取る側は、方式を決めうちにし、鍵・署名・発行者・相手・期限を確かめる
    - 信頼ポリシーの `sub` は、リポジトリと環境まで絞る。`aud` も確かめる
    - 漏れたときに使える時間は、期限と作り直しで決まる。短い資格情報なら、時間単位
    - AI のコードも、危ないトークンを渡して、断るかを確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| Base64URL を戻すとエラー | 足りない `=` を、長さが 4 の倍数になるまで足す |
| 正しい署名なのに `rsa_verify` が False | ハッシュを取るのは `ヘッダー.中身` のバイト列（Base64URL のまま）。署名の部分は含めない |
| `leeway` のトークンを断る | 期限の確かめに余裕（60 秒）を入れているか |
| `cond_ok` で、ほかのキーにも合ってしまう | キーの前半が `token.actions.githubusercontent.com:` のときだけ、後半を claim の名前として使う |
| `oidc_lab.py` のあと、コンテナが残っている | `docker ps -a` で `uitho-oidc-` を探して消す |

!!! next "次のレベル"

    次のレッスンでは、インフラを Terraform のコードで育てます。環境ごとのコピーをやめ、モジュールにまとめ、CI から変更の計画を見られるようにします。
